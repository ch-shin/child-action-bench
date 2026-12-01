"""Compare matched ChildPlay resets with aggregate egocentric BabyView appearance."""

import argparse
from collections import defaultdict
from functools import lru_cache
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import warnings
from unittest.mock import patch

import numpy as np
from PIL import Image
from scipy import ndimage, spatial
from scipy.stats import wasserstein_distance

from .babyview_envs import home_options, load_program, reset_babyview_env
from .catalog import PROJECT
from .check_babyview_privacy import scan
from .environment import ChildPlay
from .sanity_v2a import vulkan_log_device
from .verify_babyview_homes_pro import CORE_SHA, SCENARIOS

OUT = PROJECT / "results/v2b_realism_audit"
GENERATIONS = ("Core v2a", "BabyView Envs", "Homes Pro", "Homes Pro + Cluttered")
SITUATIONS = tuple(scenario.split("/")[0] for scenario in SCENARIOS)
RESETS = 20
SEED = 13013


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def capture(core, runtime, *, hd=False):
    from .verify_babyview_homes_pro import compare, rollout

    generation_names = GENERATIONS[:3] + ("Homes Pro HD",) if hd else GENERATIONS
    candidate = home_options(hd=True) if hd else None
    references, replay_rows, gallery = {}, [], {}
    if hd:
        previous = json.loads(
            (PROJECT / "results/babyview_homes_pro_v2b/audit_report.json").read_text()
        )
        replay_seeds = {row["scenario"]: row["seed"] for row in previous["homes"]}
    legacy, pro = home_options(legacy=True), home_options()
    if sum(map(len, legacy.values())) != 20 or sum(map(len, pro.values())) != 35:
        raise RuntimeError("Unexpected home catalog")
    core_sha = digest(core.parent / "Binaries/Linux/libUnrealEditor-ChildReach.so")
    if core_sha != CORE_SHA:
        raise RuntimeError("Frozen Core v2a binary hash differs")
    frames, designs = {}, {}
    for generation in GENERATIONS:
        frozen = generation == GENERATIONS[0]
        log = runtime / ("core.log" if frozen else "homes.log")
        if generation not in (GENERATIONS[0], GENERATIONS[1]):
            continue
        project = core if frozen else PROJECT / "ChildReach.uproject"
        with patch("pilot.unreal.benchmark.environment.PROJECT", project):
            flags = ("-BenchVisibility", "-PlayAuditMasks") if hd and not frozen else ()
            world = ChildPlay(log=log, extra_flags=flags)
        with world:
            for scenario, asset in SCENARIOS.items():
                situation = scenario.split("/")[0]
                if hd:
                    if frozen:
                        states, commands, _, _ = rollout(
                            world,
                            scenario,
                            replay_seeds[scenario],
                            asset,
                            "plain",
                            capture_start=False,
                        )
                        if not states[-1]["success"]:
                            raise RuntimeError(
                                f"Frozen reference failed for {scenario}"
                            )
                        references[scenario] = states, commands
                    else:
                        states, commands = references[scenario]
                        rebuilt, _, _, baseline = rollout(
                            world,
                            scenario,
                            replay_seeds[scenario],
                            asset,
                            "plain",
                            actions=commands,
                            silhouettes=True,
                        )
                        if rebuilt != states:
                            raise RuntimeError(
                                f"Plain replay differs from Core for {scenario}"
                            )
                        for home in candidate[situation]:
                            replay, _, _, observations = rollout(
                                world,
                                scenario,
                                replay_seeds[scenario],
                                asset,
                                home["id"],
                                actions=commands,
                                silhouettes=True,
                            )
                            replay_rows.append(
                                {
                                    "scene": home["id"],
                                    "scenario": scenario,
                                    "seed": replay_seeds[scenario],
                                    "states": len(replay),
                                    "exact": replay == states,
                                    "views": compare(
                                        baseline,
                                        observations,
                                        min_luma=30,
                                        allow_inherited_occlusion=True,
                                    ),
                                    "target_pixels_by_event": {
                                        event: {
                                            view: {
                                                "plain": baseline[event][view]["masks"][
                                                    "target"
                                                ],
                                                "hd": data["masks"]["target"],
                                            }
                                            for view, data in views.items()
                                        }
                                        for event, views in observations.items()
                                        if event in baseline
                                    },
                                }
                            )
                        print(f"Finished HD replay checks for {situation}", flush=True)
                for index in range(RESETS):
                    seed = 64000 + index
                    options = dict(asset=asset, split="dev")
                    if frozen:
                        room = ("plain", "everyday")[index % 2]
                        both = hd and index == 0
                        images = world.reset(
                            scenario,
                            seed,
                            "both" if both else "head",
                            room=room,
                            **options,
                        )
                        rgb = images["head"]
                        if both:
                            gallery[0, situation] = images
                        key = (generation, situation)
                        frames.setdefault(key, []).append(rgb)
                        designs.setdefault(key, []).append(room)
                        continue
                    for mode, catalog, clutter in (
                        (GENERATIONS[1], legacy, None),
                        (GENERATIONS[2], pro, None),
                        (generation_names[3], candidate, None)
                        if hd
                        else (GENERATIONS[3], pro, "cluttered"),
                    ):
                        homes = catalog.get(situation)
                        if not homes:
                            continue
                        room = homes[index % len(homes)]["id"]
                        both = hd and index == 0 and mode != GENERATIONS[1]
                        images = reset_babyview_env(
                            world,
                            scenario,
                            seed,
                            room,
                            "both" if both else "head",
                            clutter_density=clutter,
                            **options,
                        )
                        if both:
                            gallery[generation_names.index(mode), situation] = images
                        key = (mode, situation)
                        frames.setdefault(key, []).append(images["head"])
                        designs.setdefault(key, []).append(room)
        gpu, adapter = vulkan_log_device(log, "ailab")
        if str(adapter) != os.environ["CHILD_VULKAN_ADAPTER"]:
            raise RuntimeError("Vulkan adapter did not match Slurm assignment")
        print(f"Verified {generation} capture on {gpu}", flush=True)
    for key, images in frames.items():
        if len(images) != RESETS or any(
            image.shape != (288, 384, 3) or image.std() < 5 for image in images
        ):
            raise RuntimeError("Incomplete or blank simulator capture")
        np.save(runtime / f"{generation_names.index(key[0])}_{key[1]}.npy", images)
    metadata = {
        "gpu": gpu,
        "renderer": "Vulkan",
        "job": int(os.environ["SLURM_JOB_ID"]),
        "flags": os.environ["CHILD_VULKAN_RENDER_FLAGS"],
        "core_binary_sha256": core_sha,
        "homes_binary_sha256": digest(
            PROJECT / "Binaries/Linux/libUnrealEditor-ChildReach.so"
        ),
        "resolution": [384, 288],
        "reset_seeds": list(range(64000, 64000 + RESETS)),
        "design": {
            f"{generation_names.index(mode)}_{situation}": [
                {
                    "room": room,
                    "lighting": load_program(room).get("light_preset"),
                    "clutter": "cluttered"
                    if mode == GENERATIONS[3]
                    else load_program(room).get("clutter_density"),
                }
                if room.startswith("bv_")
                else {"room": room}
                for room in rooms
            ]
            for (mode, situation), rooms in designs.items()
        },
    }
    if hd:
        if len(replay_rows) != 35 or len(gallery) != 21:
            raise RuntimeError("Incomplete HD scene qualification")
        metadata["qualification"] = replay_rows
        for (index, situation), views in gallery.items():
            for view in ("head", "fixed"):
                Image.fromarray(views[view]).save(
                    runtime / f"{index}_{situation}_{view}.png"
                )
    (runtime / "capture.json").write_text(json.dumps(metadata, allow_nan=False))


@lru_cache
def metric_grid():
    rng = np.random.default_rng(SEED)
    directions = rng.normal(size=(32, 3))
    directions /= np.linalg.norm(directions, axis=1, keepdims=True)
    freq = np.hypot(np.fft.fftfreq(168)[:, None], np.fft.rfftfreq(224))
    radial = np.floor(freq * 224).astype(int)
    window = np.hanning(168)[:, None] * np.hanning(224)
    multiplicity = np.broadcast_to(np.r_[1, np.full(111, 2), 1], radial.shape)
    counts = np.bincount(radial.ravel(), weights=multiplicity.ravel())
    return directions, radial, window, counts


COLOR_SCALES = {
    "L*": (0, 100),
    "a*": (-128, 128),
    "b*": (-128, 128),
    "chroma": (0, 182),
    "luminance": (0, 1),
}
HEAT_METRICS = (
    "L*",
    "chroma",
    "canny_density",
    "spatial_clutter",
    "dynamic_range",
    "spectrum_slope",
    "high_frequency_fraction",
    "warmth",
)


def prepare(image):
    """Normalize geometry with a centered 4:3 crop and Lanczos resampling."""
    width, height = image.size
    crop_width, crop_height = min(width, height * 4 // 3), min(height, width * 3 // 4)
    left, top = (width - crop_width) // 2, (height - crop_height) // 2
    return np.asarray(
        image.convert("RGB")
        .crop((left, top, left + crop_width, top + crop_height))
        .resize((224, 168), Image.Resampling.LANCZOS)
    )


def lab_color(srgb):
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    xyz = linear @ np.array(
        [
            [0.4124564, 0.2126729, 0.0193339],
            [0.3575761, 0.7151522, 0.1191920],
            [0.1804375, 0.0721750, 0.9503041],
        ]
    )
    t = xyz / [0.95047, 1, 1.08883]
    delta = 6 / 29
    f = np.where(t > delta**3, np.cbrt(t), t / (3 * delta**2) + 4 / 29)
    return np.column_stack(
        (116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2]))
    )


def gradients(y):
    smooth = ndimage.gaussian_filter(y, 1)
    dx = ndimage.sobel(smooth, axis=1) / 8
    dy = ndimage.sobel(smooth, axis=0) / 8
    magnitude = np.hypot(dx, dy)
    yy, xx = np.indices(y.shape)
    ux = dx / np.maximum(magnitude, 1e-12)
    uy = dy / np.maximum(magnitude, 1e-12)
    forward = ndimage.map_coordinates(magnitude, (yy + uy, xx + ux), order=1)
    backward = ndimage.map_coordinates(magnitude, (yy - uy, xx - ux), order=1)
    thin = (magnitude >= forward) & (magnitude >= backward)
    edges = ndimage.binary_propagation(
        thin & (magnitude >= 0.065),
        structure=np.ones((3, 3)),
        mask=thin & (magnitude >= 0.025),
    )
    edges[[0, -1]] = False
    edges[:, [0, -1]] = False
    tiles = edges.reshape(7, 24, 8, 28).mean(axis=(1, 3))
    return edges.mean(), (magnitude >= 0.04).mean(), (tiles >= 0.02).mean()


def spectrum(y):
    _, radial, window, counts = metric_grid()
    power = np.abs(np.fft.rfft2((y - y.mean()) * window)) ** 2 / np.sum(window**2)
    power[:, 1:-1] *= 2
    summed = np.bincount(radial.ravel(), weights=power.ravel())
    curve = np.log10(np.maximum(summed[1:113] / counts[1:113], 1e-12))
    radius = np.arange(1, 113) / 224
    band = (radius >= 0.03) & (radius <= 0.25)
    slope = np.polyfit(np.log10(radius[band]), curve[band], 1)[0]
    high = summed[45:].sum() / max(summed[1:].sum(), 1e-12)
    return curve, slope, high


def histogram(values, limits, bins=128):
    counts = np.histogram(np.clip(values, *limits), bins=bins, range=limits)[0]
    return counts / counts.sum()


def photometry(rgb):
    srgb = rgb.astype(float) / 255
    y = srgb @ np.array([0.2126, 0.7152, 0.0722])
    lab = lab_color(srgb[::4, ::4].reshape(-1, 3))
    chroma = np.linalg.norm(lab[:, 1:], axis=1)
    values = (*lab.T, chroma, y.ravel())
    hist = np.stack(
        [
            histogram(v, limits)
            for v, limits in zip(values, COLOR_SCALES.values(), strict=True)
        ]
    )
    projections = (lab @ metric_grid()[0].T).T
    sliced = np.stack([histogram(row, (-202, 202), 256) for row in projections])
    canny, sobel, clutter = gradients(y)
    curve, slope, high = spectrum(y)
    maximum = srgb.max(axis=2)
    sat = (maximum - srgb.min(axis=2)) / np.maximum(maximum, 1e-12)
    positive = hist[-1][hist[-1] > 0]
    scalars = {
        "dynamic_range": np.diff(np.quantile(y, [0.05, 0.95]))[0],
        "rms_contrast": y.std(),
        "luminance_entropy": -np.sum(positive * np.log2(positive)),
        "canny_density": canny,
        "sobel_density": sobel,
        "spatial_clutter": clutter,
        "spectrum_slope": slope,
        "high_frequency_fraction": high,
        "saturation": sat.mean(),
        "warmth": lab[:, 2].mean(),
    }
    return hist, sliced, curve, scalars


def summarize(records):
    hist, sliced, curve, scalars = zip(*records, strict=True)
    return {
        "hist": np.mean(hist, axis=0),
        "sliced": np.mean(sliced, axis=0),
        "curve": np.mean(curve, axis=0),
        "scalars": {
            name: np.array([row[name] for row in scalars]) for name in scalars[0]
        },
    }


def histogram_emd(a, b, width):
    return np.abs(np.cumsum(a - b, axis=-1)[..., :-1]).sum(axis=-1) * width


def distances(reference, sim):
    gaps = {
        name: float(
            histogram_emd(reference["hist"][index], sim["hist"][index], (hi - lo) / 128)
        )
        for index, (name, (lo, hi)) in enumerate(COLOR_SCALES.items())
    }
    gaps["sliced_lab"] = float(
        histogram_emd(reference["sliced"], sim["sliced"], 404 / 256).mean()
    )
    gaps.update(
        {
            name: float(wasserstein_distance(reference["scalars"][name], values))
            for name, values in sim["scalars"].items()
        }
    )
    return gaps


def public_summary(summary):
    return {
        "color_histograms": dict(
            zip(COLOR_SCALES, summary["hist"].tolist(), strict=True)
        ),
        "lab_projection_histograms": summary["sliced"].tolist(),
        "radial_log_power": summary["curve"].tolist(),
        "frame_statistics": {
            name: {
                "mean": float(values.mean()),
                "quantiles_05_25_50_75_95": np.quantile(
                    values, [0.05, 0.25, 0.50, 0.75, 0.95]
                ).tolist(),
            }
            for name, values in summary["scalars"].items()
        },
    }


def reference_paths(root):
    """Create balanced cohort and subject samples, with identifiers confined to memory."""
    rng = np.random.default_rng(SEED)
    for cohort in ("BV", "BVPreschool"):
        subjects = defaultdict(list)
        for session in sorted((root / cohort).iterdir()):
            if re.fullmatch(r"S\d{8}", session.name) and session.is_dir():
                subjects[session.name[:5]].append(session)
        if not subjects:
            raise ValueError("Empty reference cohort")
        base, extra = divmod(400, len(subjects))
        for index, sessions in enumerate(subjects.values()):
            files = []
            for session in sessions:
                with os.scandir(session) as entries:
                    files.extend(
                        entry.path
                        for entry in entries
                        if entry.name.lower().endswith((".jpg", ".jpeg", ".png"))
                    )
            files.sort()
            n = min(base + (index < extra), len(files))
            if n:
                boundaries = np.linspace(0, len(files), n + 1, dtype=int)
                yield (
                    cohort,
                    [
                        files[rng.integers(a, b)]
                        for a, b in zip(
                            boundaries[:-1],
                            boundaries[1:],
                            strict=True,
                        )
                    ],
                )


def read_reference(path):
    # Pillow messages can contain source filenames.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(path) as image:
                return prepare(image)
    except (OSError, ValueError, SyntaxError):
        return None


def embed(models, frames):
    import torch
    from torch.nn import functional as functional

    out = {name: [] for name in models}
    with torch.inference_mode():
        for start in range(0, len(frames), 32):
            batch = np.stack(frames[start : start + 32])
            x = torch.from_numpy(batch).to("cuda").permute(0, 3, 1, 2).float() / 255
            mean = x.new_tensor([0.485, 0.456, 0.406])[None, :, None, None]
            std = x.new_tensor([0.229, 0.224, 0.225])[None, :, None, None]
            x = functional.pad((x - mean) / std, (0, 0, 28, 28))
            for name, model in models.items():
                cls = model(pixel_values=x).last_hidden_state[:, 0]
                out[name].append(functional.normalize(cls).double().cpu().numpy())
    return {name: np.concatenate(rows) for name, rows in out.items()}


def reference(root, models):
    from concurrent.futures import ThreadPoolExecutor

    records, features, cohorts = [], defaultdict(list), defaultdict(list)
    total, failures = 0, 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        for cohort, paths in reference_paths(root):
            frames = [
                frame for frame in pool.map(read_reference, paths) if frame is not None
            ]
            failures += len(paths) - len(frames)
            if not frames:
                continue
            cohorts[cohort].append(np.arange(total, total + len(frames)))
            total += len(frames)
            records.extend(pool.map(photometry, frames))
            for name, values in embed(models, frames).items():
                features[name].append(values)
    if total < 700 or any(len(cohorts[name]) < 5 for name in ("BV", "BVPreschool")):
        raise ValueError("Reference coverage below the audit minimum")
    return (
        summarize(records),
        {k: np.concatenate(v) for k, v in features.items()},
        cohorts,
        failures,
    )


def frechet(x, y):
    """Exact empirical FDD via the nuclear norm of centered sample cross-products."""
    mean_x, mean_y = x.mean(axis=0), y.mean(axis=0)
    a = (x - mean_x) / np.sqrt(len(x) - 1)
    b = (y - mean_y) / np.sqrt(len(y) - 1)
    product = a @ b.T
    gram = product.T @ product
    cross = np.sqrt(np.maximum(np.linalg.eigvalsh(gram), 0)).sum()
    return float(
        max(
            0,
            np.sum((mean_x - mean_y) ** 2) + np.sum(a * a) + np.sum(b * b) - 2 * cross,
        )
    )


def kernel(x, y, bandwidth_squared):
    return np.exp(
        -spatial.distance.cdist(x, y, metric="sqeuclidean") / (2 * bandwidth_squared)
    )


def mmd(xx, yy, xy):
    return float(max(0, xx.mean() + yy.mean() - 2 * xy.mean()))


def paired_bootstrap(cohorts, situations, repeats=200):
    rng = np.random.default_rng(SEED)
    for _ in range(repeats):
        real = np.concatenate(
            [
                groups[i]
                for groups in cohorts.values()
                for i in rng.integers(len(groups), size=len(groups))
            ]
        )
        sim = np.concatenate(
            [
                index * RESETS + rng.integers(RESETS, size=RESETS)
                for index in range(len(situations))
            ]
        )
        yield real, sim


def perceptual(cohorts, real, sim, situations):
    bandwidth = float(np.median(spatial.distance.pdist(real, "sqeuclidean")))
    if bandwidth <= 0:
        raise ValueError("Nonpositive kernel bandwidth")
    xx = kernel(real, real, bandwidth)
    matrices = {}
    results = {}
    for name, values in sim.items():
        yy, xy = kernel(values, values, bandwidth), kernel(real, values, bandwidth)
        matrices[name] = yy, xy
        results[name] = {"fdd": frechet(real, values), "mmd_squared": mmd(xx, yy, xy)}
    generations = tuple(sim)
    draws = defaultdict(list)
    for a, b in paired_bootstrap(cohorts, situations):
        boot_xx = xx[np.ix_(a, a)]
        for name, values in sim.items():
            yy, xy = matrices[name]
            draws[name].append(
                [
                    frechet(real[a], values[b]),
                    mmd(boot_xx, yy[np.ix_(b, b)], xy[np.ix_(a, b)]),
                ]
            )
    for name, values in draws.items():
        samples = np.asarray(values)
        intervals = np.quantile(samples, [0.025, 0.975], axis=0).T
        results[name].update(
            fdd_ci=intervals[0].tolist(), mmd_squared_ci=intervals[1].tolist()
        )
        previous = generations.index(name) - 1
        if previous >= 0:
            baseline = generations[previous]
            delta = samples - np.asarray(draws[baseline])
            results[name]["change_from_previous_ci"] = np.quantile(
                delta, [0.025, 0.975], axis=0
            ).T.tolist()
    return bandwidth, results


def situation_results(
    photo, real_features, sim_features, real, keys, bandwidths, generations=GENERATIONS
):
    data = {}
    for situation in SITUATIONS:
        rows = data[situation] = {}
        for generation in generations:
            key = (generation, situation)
            if key not in keys:
                rows[generation] = None
                continue
            rows[generation] = {
                "photometric_emd": distances(real, summarize(photo[key])),
                "encoders": {},
            }
            for name, x in real_features.items():
                y = sim_features[key][name]
                bandwidth = bandwidths[name]
                rows[generation]["encoders"][name] = {
                    "fdd": frechet(x, y),
                    "mmd_squared": mmd(
                        kernel(x, x, bandwidth),
                        kernel(y, y, bandwidth),
                        kernel(x, y, bandwidth),
                    ),
                }
    return data


def heat_scales(real):
    scales = {}
    for name in HEAT_METRICS:
        if name in COLOR_SCALES:
            index = list(COLOR_SCALES).index(name)
            lo, hi = COLOR_SCALES[name]
            positions = np.searchsorted(np.cumsum(real["hist"][index]), [0.25, 0.75])
            iqr = np.diff(positions)[0] * (hi - lo) / 128
        else:
            iqr = np.diff(np.quantile(real["scalars"][name], [0.25, 0.75]))[0]
        if iqr <= 0:
            raise ValueError("Heatmap normalization requires nonzero reference IQR")
        scales[name] = float(iqr)
    return scales


def measure(runtime, *, generations=GENERATIONS, release=None):
    from ..benchmark.policy import Features, REVISIONS

    capture_metadata = json.loads((runtime / "capture.json").read_text())
    models = {name: Features(name, "cuda").model for name in ("babyview", "web-dinov3")}
    if any(model.config.model_type != "dinov3_vit" for model in models.values()):
        raise ValueError("Expected two DINOv3 encoders")
    try:
        root = Path(os.environ["BABYVIEW_ROOT"])
        real, real_features, cohorts, failures = reference(root, models)
    except Exception:
        raise SystemExit("Aggregate BabyView reference computation failed") from None
    print("Aggregate BabyView reference computed", flush=True)
    photos, features = {}, {}
    for generation in generations:
        for situation in SITUATIONS:
            path = runtime / f"{generations.index(generation)}_{situation}.npy"
            if not path.is_file():
                continue
            rgb = np.load(path, allow_pickle=False)
            frames = [prepare(Image.fromarray(image)) for image in rgb]
            key = generation, situation
            photos[key] = [photometry(image) for image in frames]
            features[key] = embed(models, frames)
    del models
    shared = tuple(s for s in SITUATIONS if (generations[1], s) in photos)
    expected = {"floor", "highchair", "book_nook", "patio", "table"}
    if (
        set(shared) != expected
        or len(photos) != 26
        or any(len(rows) != RESETS for rows in photos.values())
    ):
        raise ValueError("Incomplete simulator capture")
    summaries = {
        generation: summarize([r for s in shared for r in photos[generation, s]])
        for generation in generations
    }
    result = {
        "capture": capture_metadata,
        "seed": SEED,
        "shared_situations": shared,
        "native_situations": SITUATIONS,
        "matched_frames_per_generation": len(shared) * RESETS,
        "bootstrap_replicates": 200,
        "real_reference": {
            "cohorts": {
                name: {"subjects": len(groups), "frames": sum(map(len, groups))}
                for name, groups in cohorts.items()
            },
            "decode_failures": failures,
            "aggregate": public_summary(real),
        },
        "aggregate_sim": {g: public_summary(value) for g, value in summaries.items()},
        "photometric_emd": {
            g: distances(real, value) for g, value in summaries.items()
        },
        "encoders": {},
        "heatmap_reference_iqr": heat_scales(real),
        "radial_frequency_cycles_per_pixel": (np.arange(1, 113) / 224).tolist(),
    }
    bandwidths = {}
    for name, x in real_features.items():
        sim = {
            g: np.concatenate([features[g, situation][name] for situation in shared])
            for g in generations
        }
        bandwidth, rows = perceptual(cohorts, x, sim, shared)
        bandwidths[name] = bandwidth
        result["encoders"][name] = {
            "revision": REVISIONS[name],
            "bandwidth_squared": bandwidth,
            "real_embedding_mean_norm": float(np.linalg.norm(x.mean(axis=0))),
            "real_embedding_covariance_trace": float(x.var(axis=0, ddof=1).sum()),
            "generations": rows,
        }
        print(f"Computed {name} distances and intervals", flush=True)
    result["per_situation"] = situation_results(
        photos, real_features, features, real, photos, bandwidths, generations
    )
    (release or write_release)(result, runtime)


def write_release(result, runtime):
    """Render public artifacts using aggregate results and simulator-only captures."""
    shared = result["shared_situations"]
    identical = {}
    examples = []
    for situation in SITUATIONS:
        pro = np.load(runtime / f"2_{situation}.npy", allow_pickle=False)
        clutter = np.load(runtime / f"3_{situation}.npy", allow_pickle=False)
        delta = np.abs(pro.astype(np.int16) - clutter).mean(axis=(1, 2, 3))
        identical[situation] = int(np.count_nonzero(delta == 0))
        if situation in shared:
            examples.append((float(delta.max()), situation, int(delta.argmax())))
    _, situation, index = max(examples)
    result["clutter_diagnostic"] = {
        "pixel_identical_pairs": identical,
        "thumbnail_situation": situation,
        "thumbnail_reset_seed": result["capture"]["reset_seeds"][index],
    }
    thumbnails = {
        g: prepare(
            Image.fromarray(
                np.load(runtime / f"{i}_{situation}.npy", allow_pickle=False)[index]
            )
        )
        for i, g in enumerate(GENERATIONS)
    }
    draft = runtime / "release"
    draft.mkdir(exist_ok=True)
    (draft / "realism_audit.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    (draft / "REALISM_AUDIT_REPORT.md").write_text(report(result))
    plot(result, thumbnails, draft / "babyview_realism_diagnostics.png")
    privacy(draft.rglob("*"))
    for path in draft.iterdir():
        path.replace(OUT / path.name)
    print("Published aggregate audit artifacts after privacy scan", flush=True)


def privacy(paths=None):
    if paths is None:
        paths = OUT.rglob("*")
    try:
        result = scan(Path(os.environ["BABYVIEW_ROOT"]), paths)
    except Exception:
        raise SystemExit("Privacy scan could not read all inputs") from None
    print(json.dumps(result), flush=True)
    if any(value for key, value in result.items() if key != "files_scanned"):
        raise SystemExit("Privacy scan detected restricted text")


def report(result):
    real = result["real_reference"]
    n = sum(row["frames"] for row in real["cohorts"].values())
    cohort_text = ", ".join(
        f"{row['frames']} frames from {row['subjects']} subjects in {name}"
        for name, row in real["cohorts"].items()
    )
    photos = result["photometric_emd"]
    encoders = result["encoders"]
    babyview = encoders["babyview"]["generations"]
    web = encoders["web-dinov3"]["generations"]
    core, legacy, pro, clutter = GENERATIONS
    legacy_gain = 1 - babyview[pro]["fdd"] / babyview[legacy]["fdd"]
    core_gain = 1 - babyview[pro]["fdd"] / babyview[core]["fdd"]
    identical = result["clutter_diagnostic"]["pixel_identical_pairs"]
    paired = result["matched_frames_per_generation"]
    same = sum(identical[s] for s in result["shared_situations"])
    lines = [
        "# BabyView-to-ChildPlay distributional realism",
        "",
        f"Homes Pro reduced BabyView-encoder FDD by **{legacy_gain:.1%} from BabyView Envs** "
        f"and **{core_gain:.1%} from Core v2a**. Web-encoder FDD moved from "
        f"{web[core]['fdd']:.5f} in Core to {web[pro]['fdd']:.5f} in Homes Pro. "
        f"Forcing maximum clutter left **{same}/{paired}** matched head views pixel-identical "
        f"and moved BabyView-encoder FDD from {babyview[pro]['fdd']:.5f} to "
        f"{babyview[clutter]['fdd']:.5f}.",
        "",
        f"The reference contains {n} frames ({cohort_text}). "
        "Each cohort targeted 400 frames, allocated as evenly as possible across subjects. "
        "Sampling drew one frame per equal-count interval of the sorted within-subject frame inventory.",
        "",
        f"Slurm job {result['capture']['job']} rendered offscreen Vulkan head views on an NVIDIA H200. "
        "We used 20 matched development resets per situation at 384 × 288. "
        "Core alternates plain and everyday. Legacy cycles through its four homes per supported "
        "situation. Homes Pro cycles through five homes per situation with their assigned lighting "
        "presets and default clutter. Homes Pro + Cluttered forces maximum clutter and keeps the "
        "paired home and lighting fixed. Some default Pro homes already use maximum clutter.",
        "",
        f"The main comparison uses {result['matched_frames_per_generation']} resets per generation "
        "across the five shared situations. The legacy catalog has no shelf or stroller homes. "
        "The per-situation table uses the same pooled, unlabeled real reference for every row. "
        "Differences can reflect the prevalence of scene types, objects and activities in the real "
        "sample as well as rendering quality. Frames represent reset views. Texture and edge gaps "
        "are whole-image measurements and cannot identify hand or skin realism independently.",
        "",
        "## Frozen encoder distances",
        "",
        "| Generation | BabyView FDD [95% CI] | Web FDD [95% CI] | BabyView MMD² [95% CI] | Web MMD² [95% CI] |",
        "|---|---:|---:|---:|---:|",
    ]
    for g in GENERATIONS:
        entries = []
        for metric in ("fdd", "mmd_squared"):
            for name in encoders:
                row = encoders[name]["generations"][g]
                lo, hi = row[f"{metric}_ci"]
                entries.append(f"{row[metric]:.5f} [{lo:.5f}, {hi:.5f}]")
        lines.append(f"| {g} | " + " | ".join(entries) + " |")
    lines += [
        "",
        "Images were center-cropped to 4:3, resampled to 224 × 168, ImageNet-normalized and "
        "zero-padded to 224 × 224 for the encoders. FDD uses unit-normalized CLS embeddings "
        "and the squared Gaussian Wasserstein distance with empirical covariances. "
        "MMD² uses the biased RBF estimator with squared bandwidth fixed at the median squared "
        "distance between reference embeddings. Both estimators depend on sample size. "
        "Percentile intervals use 200 bootstrap draws of subjects within cohort and paired "
        "resets within situation. Resampling can shift FDD upward through covariance rank loss, "
        "which explains the separation between points and percentile intervals in panel A. "
        "The paired change intervals in the JSON are the relevant intervals for generation contrasts.",
        "",
    ]
    for name, encoder in encoders.items():
        for before, after in zip(GENERATIONS, GENERATIONS[1:]):
            rows = encoder["generations"]
            lo, hi = rows[after]["change_from_previous_ci"][0]
            delta = rows[after]["fdd"] - rows[before]["fdd"]
            lines.append(
                f"- {name}, {before} → {after}. FDD changed {delta:+.5f} "
                f"(paired 95% interval {lo:+.5f} to {hi:+.5f})."
            )
    lines += [
        "",
        "## Photometric distances",
        "",
        "Lower values indicate closer distributions. Lab uses D65 sRGB. Pixel EMD uses fixed "
        "histogram bins, including 32 fixed 1D projections for sliced Lab. Scalar EMD uses "
        "the empirical distributions of frame statistics. Luminance metrics use gamma-encoded "
        "Rec. 709 luma on a 0–1 scale. Warmth uses mean Lab b* as a blue–yellow proxy. "
        "Canny uses Gaussian sigma 1 and normalized gradient thresholds 0.025 and 0.065. "
        "Sobel density uses threshold 0.04. Spatial clutter is the fraction of 7 × 8 "
        "image tiles with at least 2% Canny edge pixels.",
        "",
        "| Metric | Core v2a | BabyView Envs | Homes Pro | Homes Pro + Cluttered |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in photos[GENERATIONS[0]]:
        lines.append(
            f"| {name} | "
            + " | ".join(f"{photos[g][name]:.5f}" for g in GENERATIONS)
            + " |"
        )
    for before, after in zip(GENERATIONS, GENERATIONS[1:]):
        improved = [
            name
            for name in photos[before]
            if photos[after][name] < photos[before][name]
        ]
        other = [name for name in photos[before] if name not in improved]
        lines += [
            "",
            f"**{before} → {after}.** EMD decreased for {', '.join(improved) or 'zero metrics'}. "
            f"EMD was flat or increased for {', '.join(other) or 'zero metrics'}.",
        ]
    lines += [
        "",
        "FFT uses mean-subtracted luma, a separable Hann window, window-energy normalization "
        "and radial bins of width 1/224 cycles per pixel. Curves average per-frame log₁₀ power. "
        "Slope is fitted from 0.03 to 0.25 cycles/pixel. High-frequency energy is the fraction "
        "of non-DC windowed power at radii ≥ 45/224 cycles/pixel.",
        "",
        "| Population | Mean FFT slope | Mean high-frequency fraction | Mean Canny density |",
        "|---|---:|---:|---:|",
    ]
    for name, summary in {
        "Real BabyView": real["aggregate"],
        **result["aggregate_sim"],
    }.items():
        stats = summary["frame_statistics"]
        lines.append(
            f"| {name} | {stats['spectrum_slope']['mean']:.5f} | "
            f"{stats['high_frequency_fraction']['mean']:.5f} | "
            f"{stats['canny_density']['mean']:.5f} |"
        )
    lines += [
        "",
        "## Situation-level gaps",
        "",
        "Situation FDD uses 20 simulator resets per row and the same pooled real reference. "
        "These scores are descriptive. Compare generations within a situation and rank situations "
        "within this table using the same sample size. The final column lists the two largest "
        "Homes Pro photometric gaps among the eight heatmap metrics, expressed as EMD divided "
        "by the reference interquartile range.",
        "",
        f"Across all seven situations, {sum(identical.values())}/{len(identical) * RESETS} "
        "clutter pairs produced identical native RGB buffers. The figure shows the shared-situation "
        "reset with the largest mean absolute native RGB change from the clutter override.",
        "",
        "| Situation | Core FDD | Legacy FDD | Pro FDD | Cluttered FDD | Largest Pro gaps (reference IQR) |",
        "|---|---:|---:|---:|---:|---|",
    ]
    scales = result["heatmap_reference_iqr"]
    for situation, rows in result["per_situation"].items():
        values = [
            f"{rows[g]['encoders']['babyview']['fdd']:.5f}" if rows[g] else "—"
            for g in GENERATIONS
        ]
        gaps = rows[GENERATIONS[2]]["photometric_emd"]
        levers = sorted(scales, key=lambda key: gaps[key] / scales[key], reverse=True)[
            :2
        ]
        lines.append(
            f"| {situation} | "
            + " | ".join(values)
            + " | "
            + ", ".join(f"{key} ({gaps[key] / scales[key]:.2f})" for key in levers)
            + " |"
        )
    ranking = sorted(
        result["per_situation"],
        key=lambda s: result["per_situation"][s][GENERATIONS[2]]["encoders"][
            "babyview"
        ]["fdd"],
    )
    lines += [
        "",
        f"Homes Pro has its lowest BabyView-encoder FDD at **{ranking[0]}** and its highest "
        f"at **{ranking[-1]}**. The ranked gaps identify dimensions to target, while the scalar "
        "means and quantiles in the JSON show the direction of the pooled mismatches.",
        "",
    ]
    return "\n".join(lines)


def plot(result, thumbnails, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = ("#6b7280", "#c27b24", "#087f80", "#815b9e")
    labels = ("Core v2a", "BabyView\nEnvs", "Homes Pro", "Pro +\nCluttered")
    figure = plt.figure(figsize=(13.2, 10.8), layout="constrained")
    grid = figure.add_gridspec(3, 2, height_ratios=[1, 1, 0.32])
    a, b, c, d = [figure.add_subplot(grid[i, j]) for i in range(2) for j in range(2)]
    position = np.arange(4)
    for offset, (name, enc) in zip(
        (-0.09, 0.09), result["encoders"].items(), strict=True
    ):
        rows = enc["generations"]
        means = [rows[g]["fdd"] for g in GENERATIONS]
        bounds = np.array([rows[g]["fdd_ci"] for g in GENERATIONS])
        label = "BabyView DINOv3" if name == "babyview" else "Web DINOv3"
        (line,) = a.plot(position + offset, means, "o-", label=label)
        a.vlines(position + offset, bounds[:, 0], bounds[:, 1], color=line.get_color())
    a.set(
        title="A   Frozen encoder distance",
        ylabel="Fréchet DINOv3 distance",
        xticks=position,
        xticklabels=labels,
    )
    a.legend(
        frameon=False, title="Points and 95% percentile intervals", loc="center right"
    )
    photos = result["photometric_emd"]
    for offset, key, label in ((-0.19, "L*", "L* EMD"), (0.19, "chroma", "Chroma EMD")):
        b.bar(
            position + offset,
            [photos[g][key] for g in GENERATIONS],
            0.36,
            label=label,
            color="#6e96bc" if key == "L*" else "#d1ad75",
        )
    b.set(
        title="B   Color and edge density",
        ylabel="Wasserstein distance (Lab units)",
        xticks=position,
        xticklabels=labels,
    )
    b.legend(frameon=False, loc="upper left")
    edge = b.twinx()
    ref = result["real_reference"]["aggregate"]
    target = ref["frame_statistics"]["canny_density"]["quantiles_05_25_50_75_95"]
    edge.axhspan(target[1] * 100, target[3] * 100, alpha=0.14, color="#087f80")
    edge.plot(
        position,
        [
            100
            * result["aggregate_sim"][g]["frame_statistics"]["canny_density"]["mean"]
            for g in GENERATIONS
        ],
        "D-",
        color="#164b4d",
        label="Canny mean",
    )
    edge.set_ylabel("Canny edge pixels (%)")
    edge.legend(frameon=False, loc="upper right", title="Shading = real IQR")
    freq = result["radial_frequency_cycles_per_pixel"]
    c.plot(
        freq, ref["radial_log_power"], color="#111827", lw=2.4, label="Real BabyView"
    )
    for g, color in zip(GENERATIONS, colors, strict=True):
        c.plot(
            freq, result["aggregate_sim"][g]["radial_log_power"], color=color, label=g
        )
    c.set(
        title="C   Spatial-frequency power",
        xlabel="Radial frequency (cycles/pixel)",
        ylabel="Mean log₁₀ power",
        xscale="log",
    )
    c.legend(frameon=False, fontsize=8)
    scales = result["heatmap_reference_iqr"]
    matrix = np.array(
        [
            [
                rows[GENERATIONS[2]]["photometric_emd"][name] / scales[name]
                for name in HEAT_METRICS
            ]
            for rows in result["per_situation"].values()
        ]
    )
    image = d.imshow(matrix, cmap="magma", aspect="auto", vmin=0)
    heat_labels = (
        "L*",
        "Chroma",
        "Canny",
        "Clutter",
        "Range",
        "FFT slope",
        "HF energy",
        "Warmth",
    )
    d.set(
        title="D   Homes Pro gaps by situation",
        xticks=range(len(HEAT_METRICS)),
        yticks=range(len(SITUATIONS)),
        yticklabels=[s.replace("_", " ") for s in SITUATIONS],
    )
    d.set_xticklabels(heat_labels, rotation=37, ha="right")
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            d.text(
                j,
                i,
                f"{value:.2f}",
                ha="center",
                va="center",
                fontsize=8,
                color="black" if value > matrix.max() * 0.65 else "white",
            )
    figure.colorbar(image, ax=d, label="EMD / real IQR")
    strip = grid[2, :].subgridspec(1, 4)
    for i, (g, thumbnail) in enumerate(thumbnails.items()):
        axis = figure.add_subplot(strip[0, i])
        axis.imshow(thumbnail)
        location = result["clutter_diagnostic"]["thumbnail_situation"].replace("_", " ")
        axis.set_title(f"{g} · {location} simulation", fontsize=9)
        axis.axis("off")
    for axis in (a, b, c):
        axis.grid(axis="y", alpha=0.18)
        axis.set_axisbelow(True)
    figure.savefig(path, dpi=240, facecolor="white")
    plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("capture", "measure", "privacy"))
    parser.add_argument("core", nargs="?", type=Path)
    args = parser.parse_args()
    if args.stage == "capture":
        capture(args.core, Path(os.environ["AUDIT_RUNTIME"]))
    elif args.stage == "measure":
        measure(Path(os.environ["AUDIT_RUNTIME"]))
    else:
        privacy()
