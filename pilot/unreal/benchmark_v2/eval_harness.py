"""Versioned ChildPlay evaluation, CPU references and leaderboard tools."""

import argparse
from collections import defaultdict
from contextlib import ExitStack
from functools import lru_cache
import hashlib
from hashlib import file_digest
import importlib
from itertools import product
import json
from pathlib import Path
import random
import re
from statistics import mean

from .babyview_envs import (
    LIGHT_PRESETS,
    PRO_PROGRAMS,
    compile_scene,
    home_options,
    load_program,
    reset_babyview_env,
)
from .catalog import NEW_SKILLS, ROUTES, resolve, scenario_ids
from .eval_read_qa import evaluate as evaluate_read
from .eval_read_qa import load_jsonl, normalize
from .scenery import CLUTTER as CLUTTER_LEVELS

RESULTS = Path(__file__).resolve().parents[1] / "results"
KIT = RESULTS / "v2b_eval_kit"
FROZEN = "core-v2a-paper1"
V2B = "childplay-v2b"
VERSIONS = (FROZEN, V2B)
PILLARS = ("write", "read", "homes", "hybrid")
PROTOCOLS = ("offline-reference-v1", "engine-v1", "engine-nullrhi-v1")

CLUTTER = tuple(CLUTTER_LEVELS)
CHANNELS = ("depth_cm", "instance", "normals_camera", "scene_graph")
BUNDLE = RESULTS / "v2b_hybrid_buffers/sample_bundle"
GROUPS = (
    "Core v2a",
    "Stationary 28",
    "New Skills",
    "Locomotion",
    "Bimanual",
    "Multi-Step",
)


def load(path):
    return json.loads(path.read_text())


@lru_cache
def core():
    return tuple(load(RESULTS / "core_v2a_freeze/manifest.json")["scenarios"])


@lru_cache
def groups():
    from .multistep import SCENARIOS

    result = {name: [] for name in GROUPS}
    for scenario in (*scenario_ids(), *SCENARIOS):
        room, skill = scenario.split("/")
        group = "Stationary 28"
        if scenario in core():
            group = "Core v2a"
        elif skill in NEW_SKILLS:
            group = "New Skills"
        elif room in ROUTES:
            group = "Locomotion"
        elif skill in ("bimanual_lift", "hold_and_open"):
            group = "Bimanual"
        elif scenario in SCENARIOS:
            group = "Multi-Step"
        result[group].append(scenario)
    return result


@lru_cache
def homes():
    report = load(RESULTS / "babyview_homes_pro_v2b/audit_report.json")
    references = {row["env_id"]: row for row in report["homes"]}
    return tuple(
        dict(
            home,
            situation=situation,
            light=load_program(home["id"])["light_preset"],
            scenario=references[home["id"]]["scenario"],
            seed=references[home["id"]]["seed"],
            asset=references[home["id"]]["asset"],
        )
        for situation, rows in home_options().items()
        for home in rows
    )


@lru_cache
def read_items():
    return tuple(
        (split, row)
        for split in ("dev", "test")
        for row in load_jsonl(RESULTS / f"v2b_read_qa/childplay_read_v2b_{split}.jsonl")
    )


def case(pillar, item, seed, **metadata):
    return dict(pillar=pillar, id=item, seed=seed, **metadata)


@lru_cache
def _cases(version):
    if version not in VERSIONS:
        raise ValueError("Unknown release")
    scenarios = core() if version == FROZEN else sum(groups().values(), [])
    rows = [
        case("write", scenario, seed)
        for scenario in scenarios
        for seed in (
            range(3) if scenario in groups()["Multi-Step"] else range(64500, 64503)
        )
    ]
    if version == FROZEN:
        return tuple(rows)
    rows.extend(
        case("read", row["id"], row["seed"], split=split) for split, row in read_items()
    )
    rows.extend(
        case(
            "homes",
            f"{home['id']}/{light}/{clutter}",
            home["seed"],
            scenario=home["scenario"],
            home=home["id"],
            light=light,
            clutter=clutter,
            asset=home["asset"],
        )
        for home, light, clutter in product(homes(), LIGHT_PRESETS, CLUTTER)
    )
    graph = load(BUNDLE / "scene_graph.json")
    rows.extend(case("hybrid", channel, graph["seed"]) for channel in CHANNELS)
    return tuple(rows)


def cases(version=V2B):
    """Return the official case inventory as fresh dictionaries."""
    return [dict(row) for row in _cases(version)]


def key(row):
    return row["pillar"], row["id"], row["seed"]


@lru_cache
def fingerprint(version):
    digest = hashlib.sha256(json.dumps(_cases(version), sort_keys=True).encode())
    files = [RESULTS / "core_v2a_freeze/manifest.json"]
    if version == V2B:
        files += [
            RESULTS / "childplay_v2b_release/unified_verification.json",
            RESULTS / "babyview_homes_pro_v2b/audit_report.json",
            RESULTS / "core_v2b_stationary_28/qualification_train.json",
            RESULTS / "v2b_new_skills/qualification.json",
            RESULTS / "v2b_multistep/qualification.json",
            *sorted((RESULTS / "v2b_read_qa").glob("*.jsonl")),
            *sorted(PRO_PROGRAMS.glob("*.json")),
            BUNDLE / "hybrid_bundle.npz",
            BUNDLE / "scene_graph.json",
        ]
    for path in files:
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def binary_sha256(version):
    receipt = (
        "core_v2a_freeze/manifest.json"
        if version == FROZEN
        else "childplay_v2b_release/unified_verification.json"
    )
    return load(RESULTS / receipt)["binary_sha256"]


def load_submission(path):
    """Read a submission and reject duplicate JSON property names."""

    def unique_fields(pairs):
        fields = {}
        for name, value in pairs:
            if name in fields:
                raise ValueError(f"Duplicate submission property {name}")
            fields[name] = value
        return fields

    return validate_submission(
        json.loads(path.read_text(), object_pairs_hook=unique_fields)
    )


def validate_submission(submission):
    """Raise ValueError on schema, release, score or exact coverage violations."""

    def fields(value, names):
        if type(value) is not dict or set(value) != set(names.split()):
            raise ValueError(f"Expected fields {names}")

    fields(submission, "schema_version benchmark agent provenance results")
    version = submission["benchmark"]
    if (
        type(submission["schema_version"]) is not int
        or submission["schema_version"] != 1
    ):
        raise ValueError("Unknown submission schema")
    if version not in VERSIONS:
        raise ValueError("Unknown benchmark release")
    label = r"[A-Za-z0-9][A-Za-z0-9 ._+-]{0,79}"
    if not isinstance(submission["agent"], str) or not re.fullmatch(
        label, submission["agent"]
    ):
        raise ValueError("Invalid agent name")
    provenance = submission["provenance"]
    fields(
        provenance, "protocol case_sha256 evaluator_seed implementation binary_sha256"
    )
    protocol = provenance["protocol"]
    if (
        protocol not in PROTOCOLS
        or provenance["binary_sha256"]
        != (None if protocol == PROTOCOLS[0] else binary_sha256(version))
        or provenance["case_sha256"] != fingerprint(version)
        or type(provenance["evaluator_seed"]) is not int
        or not 0 <= provenance["evaluator_seed"] < 2**32
        or not isinstance(provenance["implementation"], str)
        or not re.fullmatch(r"[a-f0-9]{64}", provenance["implementation"])
    ):
        raise ValueError("Invalid provenance")
    expected = {key(row) for row in _cases(version)}
    seen = set()
    if type(submission["results"]) is not list:
        raise ValueError("Expected a results array")
    for row in submission["results"]:
        fields(row, "pillar id seed score")
        if (
            type(row["id"]) is not str
            or type(row["pillar"]) is not str
            or type(row["seed"]) is not int
        ):
            raise ValueError("Invalid result identity")
        identifier = key(row)
        if identifier not in expected or identifier in seen:
            raise ValueError(f"Unknown or duplicate case {identifier}")
        score = row["score"]
        if type(score) not in (int, float) or not 0 <= score <= 1:
            raise ValueError(f"Invalid score for {identifier}")
        if row["pillar"] != "hybrid" and score not in (0, 1):
            raise ValueError(f"Expected binary score for {identifier}")
        seen.add(identifier)
    if seen != expected:
        raise ValueError(f"Missing {len(expected - seen)} required cases")
    return submission


def evaluate(
    score_case, *, agent, implementation, version=V2B, protocol="engine-v1", seed=0
):
    """Call score_case(case) once per case and validate the finished submission."""
    results = []
    for row in cases(version):
        pillar, item, case_seed = key(row)
        results.append(
            dict(pillar=pillar, id=item, seed=case_seed, score=score_case(row))
        )
    return validate_submission(
        dict(
            schema_version=1,
            benchmark=version,
            agent=agent,
            provenance=dict(
                protocol=protocol,
                case_sha256=fingerprint(version),
                evaluator_seed=seed,
                implementation=implementation,
                binary_sha256=None
                if protocol == PROTOCOLS[0]
                else binary_sha256(version),
            ),
            results=results,
        )
    )


@lru_cache
def read_lookup():
    return {row["id"]: row for _, row in read_items()}


def qa_prompt(item):
    """Load the released visual prompt without gold answers or telemetry."""
    from .build_read_qa import frames

    row = read_lookup()[item]
    return {
        "id": item,
        "question": row["question"],
        "options": list(row["options"]),
        "images": frames(RESULTS.parent / "benchmark_data/v2a/demos", row),
    }


def score_answer(item, answer):
    row = read_lookup()[item]
    return int(
        isinstance(answer, str) and normalize(answer) == normalize(row["answer"])
    )


def read_metrics(predictions):
    """Canonical Q1–Q4 accuracy and Q5 agreement, separately by split."""
    if predictions.keys() - read_lookup().keys():
        raise ValueError("Unknown Read item IDs")
    result = {}
    for split in ("dev", "test"):
        rows = [row for subset, row in read_items() if subset == split]
        answers = {row["id"]: predictions.get(row["id"]) for row in rows}
        result[split] = evaluate_read(
            rows,
            {
                item: answer
                for item, answer in answers.items()
                if isinstance(answer, str)
            },
        )
    return result


@lru_cache
def hybrid_reference():
    import numpy as np

    graph = load(BUNDLE / "scene_graph.json")
    with np.load(BUNDLE / "hybrid_bundle.npz", allow_pickle=False) as bundle:
        arrays = {name: bundle[name] for name in CHANNELS[:-1]}
        shape = (
            len(graph["frames"]),
            len(graph["view_order"]),
            *graph["resolution_hw"],
        )
        for name, array in arrays.items():
            expected = (*shape, 3) if name == "normals_camera" else shape
            if array.shape != expected or not np.isfinite(array).all():
                raise ValueError(f"Invalid reference {name}")
        if list(bundle["tick"]) != [frame["tick"] for frame in graph["frames"]]:
            raise ValueError("Reference graph and buffers disagree on ticks")
    return arrays | {"scene_graph": graph}


def score_hybrid(channel, prediction):
    """Compare aligned outputs on the released sample bundle."""
    import numpy as np

    reference = hybrid_reference()[channel]
    if channel == "scene_graph":
        try:
            return int(
                json.dumps(prediction, sort_keys=True, allow_nan=False)
                == json.dumps(reference, sort_keys=True, allow_nan=False)
            )
        except (TypeError, ValueError):
            return 0
    prediction = np.asarray(prediction)
    if (
        prediction.shape != reference.shape
        or prediction.dtype.kind not in "iuf"
        or not np.isfinite(prediction).all()
    ):
        return 0
    if channel == "depth_cm":
        valid = reference > 0
        expected = reference[valid]
        return float(
            np.mean(
                np.abs(prediction[valid] - expected) <= np.maximum(1, expected * 0.05)
            )
        )
    if channel == "instance":
        identities = np.union1d(reference, prediction)
        if prediction.dtype.kind not in "iu" or len(identities) > 256:
            return 0
        return float(
            mean(
                float(
                    ((reference == idx) & (prediction == idx)).sum()
                    / ((reference == idx) | (prediction == idx)).sum()
                )
                for idx in identities
            )
        )
    valid = np.linalg.norm(reference, axis=-1) > 0
    normals = prediction[valid].astype("float64")
    unit = np.isclose(np.linalg.norm(normals, axis=-1), 1, atol=0.01)
    return float(
        np.mean(
            unit
            & (np.sum(normals * reference[valid], axis=-1) >= np.cos(np.deg2rad(15)))
        )
    )


def episode_type(row):
    from .environment import ChildPlay
    from .multistep import MultiStep

    if row["pillar"] not in ("write", "homes"):
        raise ValueError("Only Write and Homes have action episodes")
    scenario = row.get("scenario", row["id"])
    return MultiStep if scenario in groups()["Multi-Step"] else ChildPlay


def reset_episode(world, row):
    from .multistep import MultiStep

    scenario = row.get("scenario", row["id"])
    camera = "both" if world.render else "none"
    if row["pillar"] == "homes":
        return reset_babyview_env(
            world,
            scenario,
            row["seed"],
            row["home"],
            camera,
            clutter_density=row["clutter"],
            light_preset=row["light"],
            split="dev",
            asset=row["asset"],
            goal_mode="all",
        )
    settings = {} if isinstance(world, MultiStep) else {"goal_mode": "all"}
    return world.reset(scenario, row["seed"], camera, **settings)


def open_episode(row, *, render=True):
    """Open and reset a Write/Homes episode. The caller owns the returned world."""
    world = episode_type(row)(render=render)
    try:
        return world, reset_episode(world, row)
    except BaseException:
        world.close()
        raise


def play_episode(world, observation, act):
    route_start = world.audit["base"][0] if world.spec.get("route") else None
    for _ in range(world.spec["horizon"]):
        observation, reward, terminated, truncated = world.step(act(observation))
        if terminated or truncated:
            approached = route_start is None or (
                world.audit["arrived"] and world.audit["base"][0] - route_start >= 30
            )
            return int(
                reward == 1 and approached and not world.audit.get("wrong_target")
            )
    return 0


def rollout(row, act, *, render=True):
    """Run act(observation) until native termination and return binary success."""
    world, observation = open_episode(row, render=render)
    try:
        return play_episode(world, observation, act)
    finally:
        world.close()


class EngineCases:
    """Reuse worlds sequentially and close every world on failure."""

    def __init__(self, stack, render):
        self.stack = stack
        self.worlds = {}
        self.render = render

    def reset(self, row):
        kind = episode_type(row)
        if kind not in self.worlds:
            self.worlds[kind] = self.stack.enter_context(kind(render=self.render))
        world = self.worlds[kind]
        return world, reset_episode(world, row)


def check_engine_binary(version):
    expected = binary_sha256(version)
    binary = RESULTS.parent / "Binaries/Linux/libUnrealEditor-ChildReach.so"
    with binary.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(
                f"Project binary does not match the {version} release receipt"
            )


@lru_cache
def reference_receipts():
    native = load(RESULTS / "childplay_v2b_release/unified_verification.json")["native"]
    rows = [
        row
        for group in ("core", "stationary", "new_skills", "locomotion", "multistep")
        for row in native[group]
    ]
    rows.extend(
        dict(row, scenario=group["scenario"])
        for group in native["bimanual"]
        for row in group["expert"]
    )
    new = load(RESULTS / "v2b_new_skills/qualification.json")
    rows.extend(
        dict(row, scenario=group["scenario"])
        for group in new["qualification"]
        for row in group["trials"]
    )
    sequences = load(RESULTS / "v2b_multistep/qualification.json")
    rows.extend(
        row for group in sequences["nullrhi"].values() for row in group["episodes"]
    )
    stationary = load(RESULTS / "core_v2b_stationary_28/qualification_train.json")
    rows.extend(
        dict(row, scenario=group["scenario"])
        for group in stationary["scenarios"]
        for row in group["rows"]
    )
    return {
        (row["scenario"], row["seed"])
        for row in rows
        if row.get("passed", row.get("success", row.get("full_sequence_success")))
    }


def baseline(name, *, seed=0, version=V2B, native=False):
    """Run a CPU baseline with optional native NullRHI action episodes."""
    return baseline_report(name, seed=seed, version=version, native=native)[0]


def baseline_report(name, *, seed=0, version=V2B, native=False):
    """Return a baseline submission and the split-specific Q1–Q5 report."""
    if name not in ("random", "oracle"):
        raise ValueError("Unknown reference baseline")
    rng = random.Random(seed)
    oracle = name == "oracle"
    predictions = {}
    if native:
        check_engine_binary(version)

    def choose(target, choices):
        return target if oracle else rng.choice(choices)

    def score(row):
        pillar, item, start = key(row)
        if native and pillar in ("write", "homes"):
            from .expert import Expert
            from .multistep import MultiStep
            from .verify_multistep_v2b import Script

            world, obs = engine.reset(row)
            if oracle:
                if isinstance(world, MultiStep):
                    script = Script(world, "expert")
                    return play_episode(world, obs, lambda _: script.action())
                expert = Expert(world.spec)
                return play_episode(world, obs, lambda _: expert.action(world.audit))

            def random_action(_):
                if world.spec.get("bimanual"):
                    return [
                        value
                        for _ in range(2)
                        for value in (
                            *(rng.uniform(-1, 1) for _ in range(3)),
                            rng.random(),
                        )
                    ]
                action = [
                    *(rng.uniform(-1, 1) for _ in range(3)),
                    *(rng.uniform(-6, 6) for _ in range(3)),
                    rng.random(),
                ]
                if world.spec["route"]:
                    speed = 18 if world.spec["route"] == "crawl" else 32
                    action += [rng.uniform(0, speed), rng.uniform(-65, 65)]
                return action

            return play_episode(world, obs, random_action)
        if pillar == "write":
            receipts = reference_receipts()
            if (item, start) not in receipts:
                raise ValueError(f"No successful scenario reference for {item}")
            distractors = sorted(
                other for other, seed in receipts if seed == start and other != item
            )
            return int(choose(item, [item, *distractors[:3]]) == item)
        if pillar == "homes":
            home, light, clutter = item.split("/")
            spec = resolve(
                row["scenario"], start, "plain", "familiar", "dev", row["asset"]
            )
            compile_scene(load_program(home), spec, clutter)
            prediction = (
                choose(home, sorted(x["id"] for x in homes())),
                choose(light, LIGHT_PRESETS),
                choose(clutter, CLUTTER),
            )
            return int(prediction == (home, light, clutter))
        if pillar == "read":
            qa = read_lookup()[item]
            predictions[item] = choose(qa["answer"], qa["options"])
            return score_answer(item, predictions[item])
        reference = hybrid_reference()[item]
        if oracle:
            return score_hybrid(item, reference)
        import numpy as np

        guess = (
            {"schema_version": rng.randrange(1, 10)}
            if item == "scene_graph"
            else (
                np.random.default_rng(rng.randrange(2**32)).permutation(
                    reference, axis=0
                )
            )
        )
        return score_hybrid(item, guess)

    with ExitStack() as stack:
        engine = EngineCases(stack, render=False)
        result = evaluate(
            score,
            agent=name,
            implementation=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            version=version,
            protocol="engine-nullrhi-v1" if native else PROTOCOLS[0],
            seed=seed,
        )
    return result, read_metrics(predictions) if version == V2B else {}


def format_leaderboard_table(submissions, style="markdown"):
    """Format a single benchmark release and protocol. Scores are percentages."""
    submissions = [validate_submission(row) for row in submissions]
    if not submissions or style not in ("markdown", "latex"):
        raise ValueError("Provide submissions and a supported output style")
    first = submissions[0]
    version, protocol = first["benchmark"], first["provenance"]["protocol"]
    if any(
        (row["benchmark"], row["provenance"]["protocol"]) != (version, protocol)
        for row in submissions
    ):
        raise ValueError("Leaderboard tables require one version and protocol")
    labels = ("Write", "Read test", "Homes", "Hybrid")
    columns = labels[:1] if version == FROZEN else labels
    dev = (
        {row["id"] for split, row in read_items() if split == "dev"}
        if version == V2B
        else set()
    )
    records = [["Agent", *columns]]
    for submission in submissions:
        values = defaultdict(list)
        for row in submission["results"]:
            if row["pillar"] != "read" or row["id"] not in dev:
                values[row["pillar"]].append(row["score"])
        records.append(
            [
                submission["agent"],
                *(f"{100 * mean(values[p]):.2f}" for p in PILLARS if p in values),
            ]
        )
    title = f"{version} / {protocol} (percent)"
    if style == "markdown":
        records.insert(1, ["---", *(["---:"] * len(columns))])
        return (
            title + "\n\n" + "\n".join("| " + " | ".join(row) + " |" for row in records)
        )
    lines = [
        " & ".join(cell.replace("_", r"\_") for cell in row) + r" \\" for row in records
    ]
    lines.insert(1, r"\midrule")
    return "\n".join(
        [
            r"\begin{table}",
            r"\centering",
            r"\caption{" + title + "}",
            r"\begin{tabular}{l" + "r" * len(columns) + "}",
            r"\toprule",
            *lines,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def evaluate_agent(adapter, *, agent, implementation, version=V2B, seed=0, render=True):
    """Score an adapter with start(case), act(obs), answer(prompt), and hybrid(channel, rgb)."""
    import numpy as np

    check_engine_binary(version)
    if (
        version == V2B
        and not (RESULTS.parent / "benchmark_data/v2a/demos/manifest.json").is_file()
    ):
        raise ValueError("Install the frozen v2a demo archives for visual Read prompts")

    predictions = {}
    rgb = None

    def score(row):
        nonlocal rgb
        pillar, item, _ = key(row)
        if pillar in ("write", "homes"):
            adapter.start(row)
            world, obs = engine.reset(row)
            return play_episode(world, obs, adapter.act)
        if pillar == "read":
            predictions[item] = adapter.answer(qa_prompt(item))
            return score_answer(item, predictions[item])
        if rgb is None:
            with np.load(BUNDLE / "hybrid_bundle.npz", allow_pickle=False) as archive:
                rgb = archive["rgb"]
        # Pass a copy so a predictor cannot mutate later inputs.
        return score_hybrid(item, adapter.hybrid(item, rgb.copy()))

    with ExitStack() as stack:
        engine = EngineCases(stack, render)
        submission = evaluate(
            score,
            agent=agent,
            implementation=implementation,
            version=version,
            seed=seed,
            protocol="engine-v1" if render else "engine-nullrhi-v1",
        )
    return submission, read_metrics(predictions) if version == V2B else {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("cases", "baseline", "evaluate"):
        sub = commands.add_parser(command)
        sub.add_argument("--version", choices=VERSIONS, default=V2B)
        if command != "cases":
            sub.add_argument("--seed", type=int, default=0)
            sub.add_argument("--output", type=Path)
            sub.add_argument("--read-metrics", type=Path)
        if command == "baseline":
            sub.add_argument("name", choices=("random", "oracle"))
            sub.add_argument(
                "--native", action="store_true", help="run CPU NullRHI action episodes"
            )
        if command == "evaluate":
            sub.add_argument(
                "adapter",
                help="module:adapter_factory, called with the evaluation seed",
            )
            sub.add_argument("--nullrhi", action="store_true")
            sub.add_argument("--agent", required=True)
            sub.add_argument(
                "--implementation",
                required=True,
                help="SHA-256 of agent implementation",
            )
    commands.add_parser("validate").add_argument("file", type=Path)
    table = commands.add_parser("table")
    table.add_argument("files", type=Path, nargs="+")
    table.add_argument("--style", choices=("markdown", "latex"), default="markdown")
    args = parser.parse_args()
    if args.command == "validate":
        result = load_submission(args.file)
        print(
            f"Valid {result['benchmark']} submission with {len(result['results'])} cases"
        )
        return
    if args.command == "table":
        print(
            format_leaderboard_table(
                [load_submission(path) for path in args.files], args.style
            )
        )
        return
    metrics = {}
    if args.command == "cases":
        result = cases(args.version)
    elif args.command == "baseline":
        result, metrics = baseline_report(
            args.name, seed=args.seed, version=args.version, native=args.native
        )
    else:
        module, name = args.adapter.split(":", 1)
        adapter = getattr(importlib.import_module(module), name)(args.seed)
        result, metrics = evaluate_agent(
            adapter,
            agent=args.agent,
            implementation=args.implementation,
            seed=args.seed,
            version=args.version,
            render=not args.nullrhi,
        )
    if getattr(args, "read_metrics", None):
        args.read_metrics.write_text(
            json.dumps(metrics, indent=2, allow_nan=False) + "\n"
        )
    serialized = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if getattr(args, "output", None):
        args.output.write_text(serialized)
    else:
        print(serialized, end="")


if __name__ == "__main__":
    main()
