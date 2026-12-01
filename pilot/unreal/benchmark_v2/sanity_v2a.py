"""Run and verify the Stationary Core v2a pre-matrix sanity gate."""

import argparse
from collections import Counter, defaultdict
import ctypes as ct
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
from shutil import rmtree
import socket
from statistics import mean
import subprocess
from tempfile import TemporaryDirectory
from uuid import UUID

import numpy as np
from PIL import Image
import torch

from ..benchmark.policy import Features, REVISIONS
from .catalog import ASSETS, PROJECT, resolve
from .demonstrations import CONDITIONS, collect_balanced, cue_frame, paired_episode
from .environment import ChildPlay
from .learning import (
    ACTION_HEAD,
    BATCH_SIZE,
    DEFAULT_UPDATES,
    LEARNING_RATE,
    MIN_LEARNING_RATE,
    NONVISUAL,
    STATE_SIZE,
    WEIGHT_DECAY,
    add_head_arguments,
    checkpoint_head,
    evaluate,
    evaluation_starts,
    select,
    train,
)
from .qualify import run
from .qualify_core_v2a import EXPECTED_BINARY, SCENARIOS, fingerprint, write_json

DATA = PROJECT / "benchmark_data/v2a"
DEMOS = DATA / "demos"
OUT = PROJECT / "results/sanity_v2a"
FREEZE = PROJECT / "results/core_v2a_freeze"
ELIGIBILITY = FREEZE / "qualification_train.json"
MODES = ("state", "blind", "rgb", "random", "babyview")
SEEDS = (0, 1, 2)
SWAP_SCENARIOS = tuple(sc for sc in SCENARIOS if sc.endswith(("/reach", "/lift")))
SWAP_MODES = ("babyview", "blind")
BUDGET = 50
COUNT = 50
SPLIT = "novel_start"
STATE_THRESHOLD = 0.85
STATE_MACRO_THRESHOLD = 0.90
BLIND_MACRO_LIMIT = 0.25
ADVANTAGE_THRESHOLD = 0.20
CELL = dict(room="playroom", finish="familiar", view="head")
PREFLIGHT_DEMOS = OUT / "work/cpu_preflight/demos_v21"
PREFLIGHT = OUT / "cpu_preflight.json"
PREFLIGHT_APPROVAL = OUT / "work/preflight_approval.json"
GPU_MODELS = {"gpu": "NVIDIA A100", "pli": "NVIDIA H100", "ailab": "NVIDIA H200"}
GPU_REQUESTS = {
    "gpu": ("brenden", "a100"),
    "pli": ("child_fm", "h100"),
    "ailab": ("ailab-c-brenden", "h200"),
}


def read(path):
    return json.loads(path.read_text())


def jsonl(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def frozen_inputs():
    inputs = fingerprint()
    freeze = read(FREEZE / "manifest.json")
    if inputs != freeze["sha256"]:
        raise RuntimeError("Stationary Core v2a inputs differ from the freeze")
    key = ELIGIBILITY.relative_to(FREEZE).as_posix()
    if digest(ELIGIBILITY) != freeze["evidence_sha256"][key]:
        raise RuntimeError("Training eligibility differs from the freeze")
    return inputs


def eligibility():
    return {
        (row["scenario"], row["asset"])
        for row in read(ELIGIBILITY)["pairs"]
        if row["expert_gate"]
    }


def vulkan_adapter():
    """Match the single GPU exposed by Slurm to Vulkan's enumeration order."""
    assigned = assigned_gpu_uuid()
    vk = ct.CDLL("libvulkan.so.1")
    pointer, uint = ct.c_void_p, ct.c_uint32

    class Application(ct.Structure):
        _fields_ = [
            ("sType", uint),
            ("pNext", pointer),
            ("pApplicationName", ct.c_char_p),
            ("applicationVersion", uint),
            ("pEngineName", ct.c_char_p),
            ("engineVersion", uint),
            ("apiVersion", uint),
        ]

    class Instance(ct.Structure):
        _fields_ = [
            ("sType", uint),
            ("pNext", pointer),
            ("flags", uint),
            ("pApplicationInfo", ct.POINTER(Application)),
            ("enabledLayerCount", uint),
            ("ppEnabledLayerNames", pointer),
            ("enabledExtensionCount", uint),
            ("ppEnabledExtensionNames", pointer),
        ]

    class DeviceID(ct.Structure):
        _fields_ = [
            ("sType", uint),
            ("pNext", pointer),
            ("deviceUUID", ct.c_ubyte * 16),
            ("driverUUID", ct.c_ubyte * 16),
            ("deviceLUID", ct.c_ubyte * 8),
            ("deviceNodeMask", uint),
            ("deviceLUIDValid", uint),
        ]

    class DeviceProperties(ct.Structure):
        _fields_ = [
            ("sType", uint),
            ("pNext", pointer),
            ("properties", ct.c_uint64 * 256),
        ]

    vk.vkCreateInstance.argtypes = [ct.POINTER(Instance), pointer, ct.POINTER(pointer)]
    vk.vkEnumeratePhysicalDevices.argtypes = [
        pointer,
        ct.POINTER(uint),
        ct.POINTER(pointer),
    ]
    vk.vkGetPhysicalDeviceProperties2.argtypes = [pointer, ct.POINTER(DeviceProperties)]
    vk.vkGetPhysicalDeviceProperties2.restype = None
    vk.vkDestroyInstance.argtypes = [pointer, pointer]
    vk.vkDestroyInstance.restype = None
    app = Application(sType=0, apiVersion=(1 << 22) | (1 << 12))
    config = Instance(sType=1, pApplicationInfo=ct.pointer(app))
    instance = pointer()
    require(
        vk.vkCreateInstance(ct.byref(config), None, ct.byref(instance)) == 0,
        "Unable to create Vulkan instance to match the assigned CUDA GPU",
    )
    try:
        count = uint()
        require(
            vk.vkEnumeratePhysicalDevices(instance, ct.byref(count), None) == 0,
            "Vulkan could not count physical GPUs",
        )
        devices = (pointer * count.value)()
        require(
            vk.vkEnumeratePhysicalDevices(instance, ct.byref(count), devices) == 0,
            "Vulkan could not enumerate physical GPUs",
        )
        for index, device in enumerate(devices):
            identity = DeviceID(sType=1000071004)
            props = DeviceProperties(
                sType=1000059001, pNext=ct.cast(ct.pointer(identity), pointer)
            )
            vk.vkGetPhysicalDeviceProperties2(device, ct.byref(props))
            if bytes(identity.deviceUUID) == assigned.bytes:
                return index
    finally:
        vk.vkDestroyInstance(instance, None)
    raise RuntimeError("Vulkan did not enumerate Slurm's assigned CUDA GPU")


def slurm_identity():
    return {
        field.lower(): os.environ.get(f"SLURM_{field}")
        for field in (
            "JOB_ID",
            "ARRAY_JOB_ID",
            "ARRAY_TASK_ID",
            "JOB_PARTITION",
            "JOB_ACCOUNT",
        )
    }


def vulkan_log_device(log, partition):
    source = log.read_text(errors="replace")
    expected = GPU_MODELS[partition]
    devices = re.findall(r"LogVulkanRHI: Display: - DeviceName: ([^\n\r]+)", source)
    adapters = re.findall(r"Using device at index (\d+) of .*command line", source)
    require(
        bool(devices) and expected in devices[-1],
        f"No {expected} Vulkan renderer in {log}",
    )
    require(
        bool(adapters) and len(set(adapters)) == 1 and "-RenderOffscreen" in source,
        f"No verified offscreen Vulkan adapter in {log}",
    )
    return devices[-1], int(adapters[-1])


def simulator_evidence(log, visual):
    slurm = slurm_identity()
    evidence = dict(host=socket.gethostname(), slurm=slurm, log_sha256=digest(log))
    if visual:
        partition = slurm["job_partition"]
        gpu, adapter = vulkan_log_device(log, partition)
        require(
            str(adapter) == os.environ.get("CHILD_VULKAN_ADAPTER"),
            f"Unreal did not use the Slurm-assigned Vulkan adapter in {log}",
        )
        return dict(
            renderer="Vulkan",
            gpu=gpu,
            partition=partition,
            adapter=adapter,
            render_flags=os.environ.get("CHILD_VULKAN_RENDER_FLAGS", ""),
            nvidia_smi=subprocess.check_output(
                [
                    "nvidia-smi",
                    "--id=GPU-" + str(assigned_gpu_uuid()),
                    "--query-gpu=name,uuid,driver_version,pci.bus_id,memory.total",
                    "--format=csv",
                ],
                text=True,
            ).strip(),
            **evidence,
        )
    if "-nullrhi" not in log.read_text(errors="replace").lower():
        raise RuntimeError(f"No NullRHI launch in {log}")
    return dict(renderer="NullRHI", **evidence)


def assigned_gpu_uuid():
    if torch.cuda.device_count() != 1:
        raise RuntimeError("A visual worker must have exactly one assigned CUDA GPU")
    return UUID(str(torch.cuda.get_device_properties(0).uuid).removeprefix("GPU-"))


def parity_evidence(partition):
    if partition == "gpu":
        return None
    path = OUT / "work" / f"vulkan-parity-{partition}.json"
    require(path.is_file(), f"Run the Vulkan/NullRHI parity probe on {partition} first")
    result = read(path)
    require(
        result["exact_physics_parity"]
        and result["capture_verified"]
        and result["partition"] == partition
        and GPU_MODELS[partition] in result["gpu"],
        f"Invalid Vulkan/NullRHI parity evidence at {path}",
    )
    return result


def probe_parity(label):
    frozen_inputs()
    scenario = "floor/lift"
    episode = min((PREFLIGHT_DEMOS / scenario).glob("*/episode.json"))
    seed = read(episode)["seed"]
    visual_log = OUT / "logs" / f"{label}-vulkan.log"
    cpu_log = OUT / "logs" / f"{label}-nullrhi.log"
    print(f"Testing offscreen Vulkan for {scenario} seed {seed}", flush=True)
    with ChildPlay(render=True, log=visual_log, timeout=90) as visual:
        states, actions, images = paired_episode(visual, scenario, seed, "train")
    print(f"Replaying {len(actions)} recorded commands via NullRHI", flush=True)
    with ChildPlay(render=False, log=cpu_log) as cpu:
        replay, sent, _ = run(
            cpu,
            scenario,
            seed,
            split="train",
            room="plain",
            finish="neutral",
            actions=actions,
        )

    def physics(rows):
        return [
            {key: value for key, value in row.items() if key != "views"} for row in rows
        ]

    require(
        bool(actions)
        and states[-1]["success"]
        and np.array_equal(actions, sent)
        and physics(states) == physics(replay),
        "Offscreen Vulkan and NullRHI differ on the exact action replay",
    )
    require(
        set(images) == set(CONDITIONS)
        and all(
            len(frames) == len(actions)
            and all(
                frame["tick"] == state["tick"]
                and all(
                    frame[camera].size and frame[camera].std() > 0
                    for camera in ("head", "fixed")
                )
                for frame, state in zip(frames, states)
            )
            for frames in images.values()
        ),
        "Offscreen Vulkan did not capture both cameras across all four conditions",
    )
    evidence = simulator_evidence(visual_log, True)
    result = dict(
        **evidence,
        scenario=scenario,
        seed=seed,
        actions=len(actions),
        action_sha256=sha256(np.asarray(actions, np.float32).tobytes()).hexdigest(),
        exact_physics_parity=True,
        capture_verified=True,
        vulkan_log=str(visual_log),
        nullrhi_log=str(cpu_log),
        nullrhi=simulator_evidence(cpu_log, False),
    )
    write_json(OUT / "work" / f"vulkan-parity-{evidence['partition']}.json", result)
    print(json.dumps(result, indent=2), flush=True)


def approved_preflight():
    preflight = read(PREFLIGHT)
    protocol = preflight["protocol"]
    require(
        protocol["action_head"] == ACTION_HEAD
        and protocol["updates"] == DEFAULT_UPDATES,
        "The CPU preflight must use the frozen ActionHead",
    )
    gates = preflight["gates"]
    require(gates["blind"]["passed"], "The CPU Blind gate must pass before collection")
    if not gates["state"]["fallback_passed"]:
        require(
            PREFLIGHT_APPROVAL.is_file(),
            "The CPU State result requires research-lead approval",
        )
        approval = read(PREFLIGHT_APPROVAL)
        require(
            approval["decision"] == "approved"
            and approval["preflight_sha256"] == digest(PREFLIGHT),
            "Research-lead approval must identify the exact CPU preflight result",
        )
        return approval
    return None


def policy_dir(
    scenario, mode, updates, seed, *, preflight=False, config=ACTION_HEAD, out=OUT
):
    work = out / ("work/cpu_preflight" if preflight else "work")
    design = "chunk-{chunk_size}-exec-{exec_steps}-history-{history}".format(**config)
    if config["body_encoding"] != "scaled":
        design += "-" + config["body_encoding"]
    if config["action_support"] != "native":
        design += "-" + config["action_support"]
    return work / design / "policies" / scenario / mode / str(updates) / str(seed)


def rollout_file(folder, swap):
    return folder / ("swapped.jsonl" if swap else "original.jsonl")


def validated_rows(
    path, scenario, mode, seed, updates, swap, starts, config=ACTION_HEAD
):
    rows = jsonl(path)
    if [row["reset"] for row in rows] != [reset for reset, _ in starts]:
        raise RuntimeError(f"Unexpected evaluation starts in {path}")
    required = dict(
        **CELL,
        scenario=scenario,
        mode=mode,
        budget=BUDGET,
        policy_seed=seed,
        updates=updates,
        swap_cue=swap,
        split=SPLIT,
        initial_frame=False,
        action_head=config,
    )
    for row in rows:
        row["action_head"] = checkpoint_head(row)
        spec = resolve(
            scenario,
            row["reset"],
            split=SPLIT,
            swap_cue=swap,
            **{key: CELL[key] for key in ("room", "finish")},
        )
        required.update(
            asset=spec["asset"], foil=spec["foil"], target_slot=spec["slot"]
        )
        if any(row[key] != value for key, value in required.items()):
            raise RuntimeError(f"Unexpected rollout metadata in {path}")
        if (row["success"], row["wrong_target"]) not in ((0, 0), (1, 0), (0, 1)):
            raise RuntimeError(f"Invalid rollout outcome in {path}")
    return rows


def run_policy(
    scenario,
    mode,
    updates,
    seed,
    world,
    feats,
    device,
    starts,
    *,
    preflight=False,
    config=ACTION_HEAD,
    execution=None,
    out=OUT,
    swap_modes=SWAP_MODES,
    refresh_original=False,
):
    demos = PREFLIGHT_DEMOS if preflight else DEMOS
    folder = policy_dir(
        scenario, mode, updates, seed, preflight=preflight, config=config, out=out
    )
    model = folder / "head.pt"
    if not model.is_file():
        train(
            argparse.Namespace(
                demos=demos,
                cache=DATA / "features",
                model=model,
                skill=scenario.split("/")[1],
                mode=mode,
                budget=BUDGET,
                seed=seed,
                scenarios=[scenario],
                updates=updates,
                device=device,
                balance_assets=True,
                **config,
                **CELL,
            ),
            features=feats,
        )
    ck = torch.load(model, map_location="cpu", weights_only=True)
    ck["action_head"] = checkpoint_head(ck)
    training_demos = [
        read(episode / "episode.json")
        for episode in select(demos, [scenario], BUDGET, balance_assets=True)
    ]
    expected = dict(
        **CELL,
        mode=mode,
        seed=seed,
        budget=BUDGET,
        updates=updates,
        action_head=config,
        scenarios=[scenario],
        demos=training_demos,
        actions=7,
        encoder_revision=REVISIONS.get(mode),
    )
    if any(ck[key] != value for key, value in expected.items()):
        raise RuntimeError(f"Checkpoint does not match sanity protocol: {model}")
    swaps = (
        (False, True) if scenario in SWAP_SCENARIOS and mode in swap_modes else (False,)
    )
    for swap in swaps:
        path = rollout_file(folder, swap)
        if not path.exists() or (refresh_original and not swap):
            with TemporaryDirectory(dir=folder) as temp:
                draft = Path(temp) / path.name
                evaluate(
                    argparse.Namespace(
                        model=model,
                        output=draft,
                        device=device,
                        eligibility=ELIGIBILITY,
                        split=SPLIT,
                        count=COUNT,
                        initial_frame=False,
                        swap_cue=swap,
                    ),
                    features=feats,
                    world=world,
                )
                rows = validated_rows(
                    draft, scenario, mode, seed, updates, swap, starts, config
                )
                if execution is not None:
                    with draft.open("w") as stream:
                        for row in rows:
                            stream.write(
                                json.dumps(dict(**row, execution=execution)) + "\n"
                            )
                draft.replace(path)
        rows = validated_rows(path, scenario, mode, seed, updates, swap, starts, config)
        print(
            scenario,
            mode,
            updates,
            seed,
            f"swap={swap}",
            f"success={sum(r['success'] for r in rows)}/{COUNT}",
            f"wrong={sum(r['wrong_target'] for r in rows)}/{COUNT}",
            flush=True,
        )


def stage_cpu_controls(world, scenario, eligible):
    seeds = collect_balanced(world, PREFLIGHT_DEMOS, scenario, eligible, BUDGET)
    print(
        f"CPU preflight collected {len(seeds)} replay-verified control streams",
        flush=True,
    )
    return seeds


def worker(
    scenario,
    modes,
    label,
    *,
    preflight=False,
    config=ACTION_HEAD,
    updates=DEFAULT_UPDATES,
):
    frozen_inputs()
    eligible = eligibility()
    starts = evaluation_starts(scenario, SPLIT, COUNT, eligible)
    visual = modes[0] not in NONVISUAL
    if any((mode not in NONVISUAL) != visual for mode in modes):
        raise ValueError("Use separate CPU NullRHI and GPU Vulkan workers")
    if preflight and visual:
        raise ValueError("The preflight stores CPU control streams only")
    torch.set_num_threads(1)
    device = "cuda" if visual else "cpu"
    if visual:
        partition = os.environ["SLURM_JOB_PARTITION"]
        require(
            GPU_MODELS[partition] in torch.cuda.get_device_name(),
            f"Visual workers on {partition} require CUDA on {GPU_MODELS[partition]}",
        )
        parity_evidence(partition)
    manifest_sha256 = None if preflight else digest(DEMOS / "manifest.json")
    training_seeds = (
        None
        if preflight
        else [
            int(path.name)
            for path in select(DEMOS, [scenario], BUDGET, balance_assets=True)
        ]
    )
    execution = None
    if not preflight:
        execution = dict(host=socket.gethostname(), slurm=slurm_identity())
        if visual:
            execution.update(
                gpu=torch.cuda.get_device_name(), uuid=str(assigned_gpu_uuid())
            )
    log = OUT / "logs" / f"{label}-unreal.log"
    with ChildPlay(render=visual, log=log) as world:
        preflight_seeds = (
            stage_cpu_controls(world, scenario, eligible) if preflight else None
        )
        for mode in modes:
            feats = Features(mode, device)
            for seed in SEEDS:
                run_policy(
                    scenario,
                    mode,
                    updates,
                    seed,
                    world,
                    feats,
                    device,
                    starts,
                    preflight=preflight,
                    config=config,
                    execution=execution,
                )
    status = "preflight" if preflight else "completed"
    write_json(
        OUT / "work" / f"{label}-{status}.json",
        dict(
            scenario=scenario,
            modes=modes,
            log=str(log),
            preflight_training_seeds=preflight_seeds,
            action_head=config,
            updates=updates,
            demo_manifest_sha256=manifest_sha256,
            training_seeds=training_seeds,
            **simulator_evidence(log, visual),
        ),
    )


def expert(scenario, label):
    frozen_inputs()
    starts = evaluation_starts(scenario, SPLIT, COUNT, eligibility())
    log = OUT / "logs" / f"{label}-unreal.log"
    result = []
    with ChildPlay(render=False, log=log) as world:
        for seed, _ in starts:
            for swap in (False, True) if scenario in SWAP_SCENARIOS else (False,):
                states, _, _ = run(
                    world,
                    scenario,
                    seed,
                    split=SPLIT,
                    swap_cue=swap,
                    room=CELL["room"],
                    finish=CELL["finish"],
                )
                result.append(
                    dict(
                        reset=seed,
                        asset=world.spec["asset"],
                        swap_cue=swap,
                        success=states[-1]["success"],
                        wrong_target=states[-1]["wrong_target"],
                    )
                )
    write_json(
        OUT / "work/expert" / f"{scenario}.json",
        dict(rows=result, **simulator_evidence(log, False)),
    )
    print(
        scenario,
        Counter((r["swap_cue"], r["success"], r["wrong_target"]) for r in result),
    )


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_episode(path, scenario, eligible):
    episode = read(path / "episode.json")
    seed = int(path.name)
    spec = resolve(scenario, seed, split="train")
    require(
        0 <= seed < 50000
        and episode["seed"] == seed
        and episode["scenario"] == scenario
        and episode["asset"] == spec["asset"]
        and (scenario, spec["asset"]) in eligible
        and episode["layout"] == spec["layout"]
        and episode["target_slot"] == spec["slot"]
        and episode["replay_verified"] is True,
        f"Invalid episode metadata at {path}",
    )
    cells = [f"{room}-{finish}.npz" for room, finish in CONDITIONS]
    expected = {"episode.json", "controls.npz", *cells}
    require(
        {file.name for file in path.iterdir()} == expected,
        f"Unexpected files at {path}",
    )
    n = episode["n"]
    require(
        isinstance(n, int) and 0 < n <= spec["horizon"],
        f"Invalid action count at {path}",
    )
    with np.load(path / "controls.npz", allow_pickle=False) as controls:
        require(
            set(controls.files) == {"action", "proprio", "state", "tick"},
            f"Invalid controls at {path}",
        )
        for key, width in (("action", 7), ("proprio", 12), ("state", STATE_SIZE)):
            arr = controls[key]
            require(
                arr.dtype == np.float32
                and arr.shape == (n, width)
                and np.isfinite(arr).all(),
                f"Invalid {key} at {path}",
            )
            if key == "action":
                require(
                    sha256(arr.tobytes()).hexdigest() == episode["action_sha256"],
                    f"Action SHA mismatch at {path}",
                )
        tick = controls["tick"]
        require(
            tick.dtype == np.int64
            and tick.shape == (n,)
            and np.all(np.diff(tick) == 3)
            and 1 <= episode["terminal_tick"] - tick[-1] <= 3,
            f"Invalid decision ticks at {path}",
        )
    targets = {}
    for finish in ("neutral", "familiar"):
        thumbnail = PROJECT / "Content/PlayV2/cues" / f"{episode['asset']}_{finish}.png"
        with Image.open(thumbnail) as image:
            targets[finish] = cue_frame(np.asarray(image.convert("RGB")))
    for name in cells:
        with np.load(path / name, allow_pickle=False) as images:
            require(
                set(images.files) == {"head", "fixed", "cue", "tick"},
                f"Invalid paired fields in {path / name}",
            )
            require(
                np.array_equal(images["tick"], tick),
                f"Misaligned decision ticks in {path / name}",
            )
            for field, shape in (
                ("head", (n, 168, 224, 3)),
                ("fixed", (n, 168, 224, 3)),
                ("cue", (168, 224, 3)),
            ):
                arr = images[field]
                require(
                    arr.shape == shape and arr.dtype == np.uint8,
                    f"Invalid {field} in {path / name}",
                )
                if field != "cue":
                    require(
                        np.ptp(arr[0]) > 0,
                        f"Blank reset frame in {path / name} {field}",
                    )
            finish = name.removesuffix(".npz").split("-")[1]
            require(
                np.array_equal(images["cue"], targets[finish]),
                f"Wrong target thumbnail in {path / name}",
            )
    episode["file_sha256"] = {name: digest(path / name) for name in sorted(expected)}
    return episode


def collection_attempts():
    attempts = defaultdict(lambda: defaultdict(set))
    for log in sorted((OUT / "work").glob("demos-*-collection.jsonl")):
        for row in jsonl(log):
            attempts[row["scenario"]][row["seed"]].add(row["outcome"])
    return attempts


def restore_collection_evidence(audit):
    """Verify collection that finished before a missing batch-shell `rg` command."""
    _, array, index, _ = audit.stem.split("-")
    scenario = SCENARIOS[int(index)]
    accepted = {
        row["seed"]
        for row in jsonl(audit)
        if row["scenario"] == scenario and row["outcome"] in ("verified", "existing")
    }
    if len(accepted) != 100:
        return None
    task = f"{array}_{index}"
    fields = "JobID,JobIDRaw,Partition,Account,NodeList,State,ExitCode,StdOut%500"
    records = subprocess.check_output(
        ["sacct", "-X", "-nP", "-j", task, "-o", fields], text=True
    ).splitlines()
    matching = [line.split("|") for line in records if line.startswith(task + "|")]
    if len(matching) != 1:
        return None
    _, job, partition, account, host, state, exit_code, stdout = matching[0]
    if (state, exit_code) != ("FAILED", "127:0"):
        return None
    batch_log = Path(
        stdout.replace("%A", array).replace("%a", index).replace("%j", job)
    )
    batch = batch_log.read_text(errors="replace")
    if (
        f"{scenario} collected 100 replay-verified demonstrations" not in batch
        or "rg: command not found" not in batch
    ):
        return None
    path = OUT / "logs" / f"demos-{array}-{index}-demos-unreal.log"
    gpu, adapter = vulkan_log_device(path, partition)
    smi = next(line for line in batch.splitlines() if line.startswith(gpu + ", "))
    native = path.read_text(errors="replace")
    require(
        f"-graphicsadapter={adapter}" in native and "Log file closed" in native,
        f"Incomplete Vulkan provenance for {task}",
    )
    parity = parity_evidence(partition)
    result = dict(
        scenario=scenario,
        renderer="Vulkan",
        gpu=gpu,
        partition=partition,
        adapter=adapter,
        render_flags=parity["render_flags"] if parity else "",
        host=host,
        nvidia_smi=smi,
        log=str(path),
        log_sha256=digest(path),
        batch_log=str(batch_log),
        batch_log_sha256=digest(batch_log),
        batch_postcheck_exit_code=exit_code,
        slurm=dict(
            job_id=job,
            array_job_id=array,
            array_task_id=index,
            job_partition=partition,
            job_account=account,
        ),
    )
    write_json(audit.with_suffix(".json"), result)
    return result


def collection_provenance():
    records = []
    for audit in sorted((OUT / "work").glob("demos-*-collection.jsonl")):
        path = audit.with_suffix(".json")
        row = read(path) if path.is_file() else restore_collection_evidence(audit)
        if row is None:
            continue
        partition = row["partition"]
        require(
            row["renderer"] == "Vulkan"
            and GPU_MODELS[partition] in row["gpu"]
            and row["slurm"]["array_job_id"]
            and row["slurm"]["job_partition"] == partition
            and digest(Path(row["log"])) == row["log_sha256"],
            f"Invalid collection provenance at {path}",
        )
        records.append(dict(**row, audit=str(audit), audit_sha256=digest(audit)))
    return records


def verify_scenario(scenario, eligible, attempts):
    folder = DEMOS / scenario
    staging = [
        p for p in folder.glob(".collect-*") if p.is_dir() and not p.is_symlink()
    ]
    paths = sorted(set(folder.iterdir()) - set(staging), key=lambda p: int(p.name))
    require(len(paths) == 100, f"{scenario} has {len(paths)} episode directories")
    for path in staging:
        rmtree(path)
    episodes = [verify_episode(path, scenario, eligible) for path in paths]
    seeds = [ep["seed"] for ep in episodes]
    assets = sorted(asset for sc, asset in eligible if sc == scenario)
    quotas = Counter(assets[i % len(assets)] for i in range(100))
    counts = Counter(ep["asset"] for ep in episodes)
    require(counts == quotas, f"Unexpected training asset balance for {scenario}")
    require(
        all(attempts[seed] & {"verified", "existing"} for seed in seeds),
        f"Missing collection evidence for {scenario}",
    )
    skipped = {
        outcome: sorted(
            seed
            for seed, values in attempts.items()
            if outcome in values and seed not in seeds
        )
        for outcome in ("expert_failure", "replay_failure")
    }
    return dict(
        count=len(episodes),
        replay_verified=len(episodes),
        seeds=seeds,
        asset_counts=dict(sorted(counts.items())),
        category_counts=dict(
            sorted(Counter(ASSETS[ep["asset"]]["category"] for ep in episodes).items())
        ),
        target_slot_counts=dict(
            sorted(Counter(str(ep["target_slot"]) for ep in episodes).items())
        ),
        skipped=skipped,
        episodes=episodes,
    )


def manifest():
    from concurrent.futures import ThreadPoolExecutor

    frozen_inputs()
    approval = approved_preflight()
    jobs = collection_provenance()
    require(
        {row["scenario"] for row in jobs} == set(SCENARIOS),
        "Missing Vulkan/Slurm collection evidence",
    )
    partitions = sorted({job["partition"] for job in jobs})
    eligible = eligibility()
    attempts = collection_attempts()
    with ThreadPoolExecutor(max_workers=len(SCENARIOS)) as pool:
        tasks = {
            scenario: pool.submit(
                verify_scenario, scenario, eligible, attempts[scenario]
            )
            for scenario in SCENARIOS
        }
        scenarios = {scenario: task.result() for scenario, task in tasks.items()}
    for situation in ("floor", "highchair"):
        require(
            {p.name for p in (DEMOS / situation).iterdir()}
            == {"reach", "lift", "push", "open"},
            f"Unexpected scenario directories under {DEMOS / situation}",
        )
    require(
        {p.name for p in DEMOS.iterdir()} <= {"floor", "highchair", "manifest.json"},
        f"Unexpected entries in {DEMOS}",
    )
    files = {}
    for scenario, result in scenarios.items():
        for ep in result["episodes"]:
            files.update(
                {
                    f"{scenario}/{ep['seed']}/{name}": sha
                    for name, sha in ep["file_sha256"].items()
                }
            )
    verification = sha256(
        "".join(f"{sha}  {name}\n" for name, sha in sorted(files.items())).encode()
    ).hexdigest()
    result = dict(
        release="Stationary Core v2a",
        binary_sha256=EXPECTED_BINARY,
        eligibility=str(ELIGIBILITY),
        eligibility_sha256=digest(ELIGIBILITY),
        conditions=[f"{room}-{finish}" for room, finish in CONDITIONS],
        cameras=["head", "fixed"],
        gpu_partitions=partitions,
        manifest_slurm=slurm_identity(),
        collection_jobs=jobs,
        fallback_gpu_parity={
            partition: parity_evidence(partition)
            for partition in partitions
            if partition != "gpu"
        },
        preflight_approval=approval,
        expected_episodes=800,
        replay_verified=sum(row["replay_verified"] for row in scenarios.values()),
        replay_failures_skipped=sum(
            len(row["skipped"]["replay_failure"]) for row in scenarios.values()
        ),
        expert_failures_skipped=sum(
            len(row["skipped"]["expert_failure"]) for row in scenarios.values()
        ),
        verification=dict(
            files_verified=len(files),
            pairs_verified_per_camera_and_condition=800,
            asset_balance="Equal quotas where divisible. Remainders assigned in alphabetical asset order.",
            sorted_sha256sum_listing_sha256=verification,
            native_replay="same_trajectory on the exact saved float32 action sequence",
            alignment="Both cameras captured at each shared pre-action tick in each of four conditions",
        ),
        scenarios=scenarios,
    )
    write_json(DEMOS / "manifest.json", result)
    print(
        f"Verified {result['replay_verified']} episodes and {len(files)} files, SHA-256 {verification}",
        flush=True,
    )


def rates(rows):
    result = dict(episodes=len(rows))
    for field in ("success", "wrong_target"):
        count = sum(row[field] for row in rows)
        result.update({f"{field}_count": count, f"{field}_rate": count / len(rows)})
    return result


def mean_rates(results):
    return {
        field: mean(row[field] for row in results)
        for field in ("success_rate", "wrong_target_rate")
    }


def per_policy(
    scenario,
    mode,
    starts,
    *,
    updates=DEFAULT_UPDATES,
    swap=False,
    preflight=False,
    config=ACTION_HEAD,
    out=OUT,
):
    results = {}
    rows = {}
    for seed in SEEDS:
        folder = policy_dir(
            scenario, mode, updates, seed, preflight=preflight, config=config, out=out
        )
        path = rollout_file(folder, swap)
        rows[seed] = validated_rows(
            path, scenario, mode, seed, updates, swap, starts, config
        )
        results[str(seed)] = dict(
            **rates(rows[seed]),
            rollout=str(path),
            rollout_sha256=digest(path),
            checkpoint=str(folder / "head.pt"),
            checkpoint_sha256=digest(folder / "head.pt"),
        )
        if not preflight:
            execution = rows[seed][0]["execution"]
            require(
                execution["slurm"]["array_job_id"]
                and all(row["execution"] == execution for row in rows[seed]),
                f"Invalid rollout execution provenance in {path}",
            )
            results[str(seed)]["execution"] = execution
    return dict(**mean_rates(list(results.values())), per_seed=results), rows


def outcome(row):
    if row["success"]:
        return "success"
    return "wrong_target" if row["wrong_target"] else "timeout"


def pose_matches(original, swapped):
    for left, right in (("object", "foil_position"), ("foil_position", "object")):
        if not np.allclose(original[left], swapped[right], rtol=0, atol=0.02):
            return False
    for left, right in (
        ("object_rotation", "foil_rotation"),
        ("foil_rotation", "object_rotation"),
    ):
        delta = (np.asarray(original[left]) - swapped[right] + 180) % 360 - 180
        if not np.all(np.abs(delta) <= 0.15):
            return False
    return original["hand_state"] == swapped["hand_state"]


def matched_pairs(original, swapped, scenario, eligible):
    pairs = list(zip(original, swapped, strict=True))
    cross = Counter()
    for base, changed in pairs:
        require(
            base["reset"] == changed["reset"]
            and base["policy_seed"] == changed["policy_seed"]
            and base["asset"] == changed["foil"]
            and base["foil"] == changed["asset"]
            and base["target_slot"] == 1 - changed["target_slot"]
            and base["start"]["cue_sha256"] != changed["start"]["cue_sha256"],
            f"Invalid cue reversal for {scenario} reset {base['reset']}",
        )
        cross[f"{outcome(base)}/{outcome(changed)}"] += 1
    good = [
        (base, changed)
        for base, changed in pairs
        if (scenario, changed["asset"]) in eligible
    ]
    return dict(
        pairs=len(pairs),
        outcomes=dict(sorted(cross.items())),
        both_success=cross["success/success"],
        both_wrong_target=cross["wrong_target/wrong_target"],
        same_physical_slot=cross["success/wrong_target"]
        + cross["wrong_target/success"],
        pose_matches=sum(
            pose_matches(base["start"], changed["start"]) for base, changed in pairs
        ),
        identical_initial_frames=(
            sum(
                base["start"]["frame_sha256"] == changed["start"]["frame_sha256"]
                for base, changed in pairs
            )
            if "frame_sha256" in pairs[0][0]["start"]
            else None
        ),
        both_assets_qualified=dict(
            pairs=len(good),
            original=rates([base for base, _ in good]) if good else None,
            swapped=rates([changed for _, changed in good]) if good else None,
        ),
    )


def expert_metrics(scenario, starts):
    data = read(OUT / "work/expert" / f"{scenario}.json")
    result = {}
    for swap in (False, True) if scenario in SWAP_SCENARIOS else (False,):
        rows = [row for row in data["rows"] if row["swap_cue"] == swap]
        expected = [
            resolve(scenario, seed, split=SPLIT, swap_cue=swap)["asset"]
            for seed, _ in starts
        ]
        require(
            [row["reset"] for row in rows] == [seed for seed, _ in starts]
            and [row["asset"] for row in rows] == expected
            and data["renderer"] == "NullRHI",
            f"Unexpected expert reference data for {scenario}",
        )
        result["swapped" if swap else "original"] = rates(rows)
    return result


def aggregate_rollouts():
    eligible = eligibility()
    results, grounding, starts_by_scenario, experts = {}, {}, {}, {}
    for scenario in SCENARIOS:
        starts = evaluation_starts(scenario, SPLIT, COUNT, eligible)
        experts[scenario] = expert_metrics(scenario, starts)
        starts_by_scenario[scenario] = [
            dict(
                seed=seed,
                asset=asset,
                target_slot=resolve(scenario, seed, split=SPLIT)["slot"],
            )
            for seed, asset in starts
        ]
        results[scenario] = {}
        for mode in MODES:
            original, original_rows = per_policy(scenario, mode, starts)
            results[scenario][mode] = original
            if scenario in SWAP_SCENARIOS and mode in SWAP_MODES:
                swapped, swapped_rows = per_policy(scenario, mode, starts, swap=True)
                paired = matched_pairs(
                    [row for seed in SEEDS for row in original_rows[seed]],
                    [row for seed in SEEDS for row in swapped_rows[seed]],
                    scenario,
                    eligible,
                )
                paired["per_seed"] = {
                    str(seed): matched_pairs(
                        original_rows[seed], swapped_rows[seed], scenario, eligible
                    )
                    for seed in SEEDS
                }
                grounding.setdefault(scenario, {})[mode] = dict(
                    original=original, swapped=swapped, paired=paired
                )
    macro = {}
    for mode in MODES:
        selected = [result[mode] for result in results.values()]
        macro[mode] = dict(
            **mean_rates(selected),
            per_seed={
                str(seed): mean_rates(
                    [item["per_seed"][str(seed)] for item in selected]
                )
                for seed in SEEDS
            },
        )
    return results, macro, grounding, starts_by_scenario, experts


def control_gates(results, macro):
    state_pass = {
        sc: row["state"]["success_rate"] >= STATE_THRESHOLD
        for sc, row in results.items()
    }
    state_macro = macro["state"]["success_rate"]
    push_minimum = min(
        row["state"]["success_rate"]
        for sc, row in results.items()
        if sc.endswith("/push")
    )
    return dict(
        state=dict(
            passed=all(state_pass.values()) and state_macro >= STATE_MACRO_THRESHOLD,
            fallback_passed=sum(state_pass.values()) >= 7
            and state_macro >= STATE_MACRO_THRESHOLD
            and push_minimum >= 0.75,
            threshold=STATE_THRESHOLD,
            macro_threshold=STATE_MACRO_THRESHOLD,
            macro_success_rate=state_macro,
            minimum_push_success_rate=push_minimum,
            per_scenario=state_pass,
        ),
        blind=dict(
            passed=macro["blind"]["success_rate"] < BLIND_MACRO_LIMIT,
            macro_threshold=BLIND_MACRO_LIMIT,
            macro_success_rate=macro["blind"]["success_rate"],
            macro_wrong_target_rate=macro["blind"]["wrong_target_rate"],
            wrong_target_reference_range=[0.35, 0.45],
        ),
    )


def preflight_result(config=ACTION_HEAD, updates=DEFAULT_UPDATES):
    eligible = eligibility()
    results, blind_swap = {}, {}
    for scenario in SCENARIOS:
        starts = evaluation_starts(scenario, SPLIT, COUNT, eligible)
        results[scenario] = {
            mode: per_policy(
                scenario, mode, starts, preflight=True, config=config, updates=updates
            )[0]
            for mode in NONVISUAL
        }
        if scenario in SWAP_SCENARIOS:
            blind_swap[scenario] = per_policy(
                scenario,
                "blind",
                starts,
                preflight=True,
                config=config,
                updates=updates,
                swap=True,
            )[0]
    macro = {
        mode: mean_rates([row[mode] for row in results.values()]) for mode in NONVISUAL
    }
    return dict(
        protocol=dict(
            **CELL,
            renderer="NullRHI",
            budget=BUDGET,
            episodes_per_policy=COUNT,
            policy_seeds=SEEDS,
            split=SPLIT,
            action_head=config,
            updates=updates,
            eligibility=str(ELIGIBILITY),
        ),
        per_scenario=results,
        blind_swap_cue=blind_swap,
        macro=macro,
        gates=control_gates(results, macro),
    )


def difference(a, b):
    return a["success_rate"] - b["success_rate"]


def sanity_gates(results, macro, grounding):
    advantage = difference(macro["babyview"], macro["blind"])
    headroom = difference(macro["state"], macro["babyview"])
    per_scenario = {}
    for sc, entries in grounding.items():
        baby = entries["babyview"]
        blind = entries["blind"]
        per_scenario[sc] = (
            baby["paired"]["pose_matches"]
            == blind["paired"]["pose_matches"]
            == COUNT * len(SEEDS)
            and baby["paired"]["both_success"] > blind["paired"]["both_success"]
            and baby["paired"]["both_success"] > baby["paired"]["same_physical_slot"]
            and difference(baby["swapped"], blind["swapped"]) > 0
        )
    return dict(
        **control_gates(results, macro),
        babyview_over_blind=dict(
            passed=advantage >= ADVANTAGE_THRESHOLD,
            threshold=ADVANTAGE_THRESHOLD,
            macro_advantage=advantage,
            scenario_advantage={
                sc: difference(row["babyview"], row["blind"])
                for sc, row in results.items()
            },
        ),
        cue_grounding=dict(
            passed=all(per_scenario.values()),
            per_scenario=per_scenario,
            rule="On each scenario, physical resets match after swapping object roles, BabyView succeeds under both cues more often than it selects the same physical slot, and BabyView exceeds Blind on swapped success and both-cue success.",
        ),
        headroom=dict(
            passed=headroom > 0,
            macro_state_minus_babyview=headroom,
            rule="Privileged state has higher macro-average success than BabyView at the common update budget.",
            per_scenario={
                sc: difference(row["state"], row["babyview"])
                for sc, row in results.items()
            },
        ),
    )


def pct(value):
    return f"{value:.1%}"


def pp(value):
    return f"{value * 100:+.1f} pp"


def score(row):
    return f"{pct(row['success_rate'])} / {pct(row['wrong_target_rate'])}"


def passfail(passed):
    return "Pass" if passed else "Fail"


def summary(report):
    demo = report["demonstration_manifest_summary"]
    web = report["web_dinov3_cache_status"]
    gates = report["sanity_gates"]
    outcomes = report["baseline"]
    grounding = report["swap_cue"]
    protocol = report["protocol"]
    head = protocol["action_head"]
    vision = report["vision_necessity"]
    hardware = ", ".join(
        f"{row['gpu']} on `{row['partition']}`"
        for row in report["slurm_provenance"]["visual_hardware"]
    )
    cache_label = (
        "Available offline"
        if web["available_offline"]
        else f"Unavailable offline ({web['reason']})"
    )
    lines = [
        "# Stationary Core v2a pre-matrix sanity gate",
        "",
        f"**{passfail(report['all_gates_passed'])}.** {demo['replay_verified']}/800 paired demonstrations verified. "
        f"{demo['replay_failures_skipped']} replay failures and {demo['expert_failures_skipped']} expert failures skipped. "
        f"Web DINOv3 is {cache_label.lower()}. Revision `{web['revision']}`. "
        f"Della CPU NullRHI and Vulkan on {hardware}. $0 Lambda spend.",
        "",
        f"**ActionHead.** {head['chunk_size']} actions predicted per query, {head['exec_steps']} executed, "
        f"{head['history']} frame(s) of normalized proprioception and previous action. "
        "State adds 21 current privileged values with relative positions. "
        "Each action channel is bounded by the training demonstrations. "
        "Visual modes share a 16-channel 1×1 readout "
        "on the 8×8 feature grid and a mean-pooled cue. The 256 → 128 MLP uses LayerNorm "
        f"and GELU, trained for {protocol['updates']:,} MSE updates with batch {BATCH_SIZE}, AdamW "
        f"(weight decay {WEIGHT_DECAY:g}), and cosine LR {LEARNING_RATE:g} → {MIN_LEARNING_RATE:g}.",
    ]
    lines.extend(
        [
            "",
            "**Closed loop.** Success / wrong target, three seeds × 50 shared novel starts. "
            "Budget 50, playroom/familiar/head.",
            "",
            "| Scenario | State | Blind | RGB | Random | BabyView |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for sc, entries in [
        *outcomes["per_scenario"].items(),
        ("**Macro**", outcomes["macro"]),
    ]:
        lines.append(
            "| " + " | ".join([sc, *(score(entries[mode]) for mode in MODES)]) + " |"
        )
    lines.extend(
        [
            "",
            "**Cue reversal.** Original → swapped success / wrong target. Both cues gives paired successes out of 150.",
            "",
            "| Scenario | BabyView | Blind | Both cues, BabyView / Blind | Gate |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for sc, entries in grounding["per_scenario"].items():
        baby, blind = (entries[mode] for mode in SWAP_MODES)
        lines.append(
            f"| {sc} | {score(baby['original'])} → {score(baby['swapped'])} | "
            f"{score(blind['original'])} → {score(blind['swapped'])} | "
            f"{baby['paired']['both_success']} / {blind['paired']['both_success']} | {passfail(gates['cue_grounding']['per_scenario'][sc])} |"
        )
    lines.extend(
        [
            "",
            f"**Thresholds.** {passfail(gates['state']['passed'])} for State ≥85% per scenario and ≥90% macro. "
            f"{passfail(gates['blind']['passed'])} for Blind <25% macro. "
            f"{passfail(gates['babyview_over_blind']['passed'])} for BabyView − Blind ≥20 pp macro "
            f"({pp(gates['babyview_over_blind']['macro_advantage'])}). "
            f"{passfail(gates['cue_grounding']['passed'])} for cue grounding. "
            f"{passfail(gates['headroom']['passed'])} for State headroom over BabyView "
            f"({pp(gates['headroom']['macro_state_minus_babyview'])}).",
            f"BabyView − Random is {pp(vision['macro_babyview_minus_random'])} macro.",
            "",
        ]
    )
    recommendation = report["task_7_recommendation"]
    lines.extend(
        [
            f"**Task 7.** {recommendation['action']}",
            "",
        ]
    )
    return "\n".join(lines)


def checked_feature_cache(demos, training_seeds, *, modes=MODES):
    root = DATA / "features"
    cell = f"{CELL['room']}-{CELL['finish']}.npz"
    expected = {
        row["file_sha256"][cell]: row["n"]
        for scenario, item in demos["scenarios"].items()
        for row in item["episodes"]
        if row["seed"] in training_seeds[scenario]
    }
    counts = {}
    for mode in modes:
        if mode in NONVISUAL:
            continue
        cache = root / mode / REVISIONS.get(mode, "rgb")
        channels = 3 if mode == "rgb" else 768
        for capture_sha256, frames in expected.items():
            for name, count in ((CELL["view"], frames), ("cue", 1)):
                path = cache / capture_sha256 / f"{name}.npy"
                array = np.load(path, mmap_mode="r", allow_pickle=False)
                require(
                    array.shape == (count, channels, 8, 8)
                    and array.dtype == np.float16,
                    f"Invalid cached features at {path}",
                )
        counts[mode] = len(expected)
    return dict(path=str(root), cell=cell, view=CELL["view"], unique_episodes=counts)


def report():
    inputs = frozen_inputs()
    approval = approved_preflight()
    manifest_path = DEMOS / "manifest.json"
    demos = read(manifest_path)
    require(
        demos["replay_verified"] == 800,
        "A verified 800-episode demo manifest is required",
    )
    demo_summary = {
        key: demos[key]
        for key in (
            "replay_verified",
            "expected_episodes",
            "replay_failures_skipped",
            "expert_failures_skipped",
            "verification",
        )
    }
    demo_summary.update(
        path=str(manifest_path),
        sha256=digest(manifest_path),
        scenarios={
            sc: {key: val for key, val in row.items() if key != "episodes"}
            for sc, row in demos["scenarios"].items()
        },
    )
    web = read(OUT / "web_dinov3_cache_status.json")
    data, macro, paired, starts, experts = aggregate_rollouts()
    gates = sanity_gates(data, macro, paired)
    passed = all(gate["passed"] for gate in gates.values())
    workers = worker_provenance()
    require(
        {(row["scenario"], mode) for row in workers for mode in row["modes"]}
        == {(sc, mode) for sc in SCENARIOS for mode in MODES},
        "Missing CPU NullRHI or Vulkan worker evidence",
    )
    training_seeds = {
        sc: [
            int(path.name) for path in select(DEMOS, [sc], BUDGET, balance_assets=True)
        ]
        for sc in SCENARIOS
    }
    for row in workers:
        require(
            row["slurm"]["array_job_id"]
            and row["training_seeds"] == training_seeds[row["scenario"]]
            and digest(Path(row["log"])) == row["log_sha256"],
            f"Invalid policy job provenance at {row['log']}",
        )
    hardware = sorted(
        {
            (row["partition"], row["gpu"])
            for row in workers + demos["collection_jobs"]
            if row["renderer"] == "Vulkan"
        }
    )
    encoders = list(MODES)
    encoders.append("web-dinov2")
    result = dict(
        release="Stationary Core v2a",
        lambda_spend_usd=0,
        frozen_inputs_sha256=inputs,
        web_dinov3_cache_status=web,
        demonstration_manifest_summary=demo_summary,
        feature_cache=checked_feature_cache(demos, training_seeds),
        slurm_provenance=dict(
            visual_hardware=[dict(partition=part, gpu=gpu) for part, gpu in hardware],
            collection_jobs=demos["collection_jobs"],
            manifest_job=demos["manifest_slurm"],
            policy_jobs=workers,
            report_job=slurm_identity(),
            fallback_gpu_parity={
                part: parity_evidence(part) for part, _ in hardware if part != "gpu"
            },
        ),
        protocol=dict(
            **CELL,
            budget=BUDGET,
            policy_seeds=SEEDS,
            episodes_per_policy=COUNT,
            updates=DEFAULT_UPDATES,
            action_head=dict(
                **ACTION_HEAD,
                actions=7,
                proprio_size=12,
                privileged_size=STATE_SIZE,
                hidden_layers=[256, 128],
                normalization="LayerNorm after both hidden linear layers",
                activation="GELU",
                projection_channels=16,
                scene_grid=[8, 8],
                cue_pool="spatial mean",
                loss="MSE on normalized actions, repeating terminal action for padding",
                batch_size=BATCH_SIZE,
                optimizer="AdamW",
                weight_decay=WEIGHT_DECAY,
                lr_schedule="cosine",
                lr_start=LEARNING_RATE,
                lr_end=MIN_LEARNING_RATE,
            ),
            gpu_partitions=sorted({part for part, _ in hardware}),
            random_encoder_seed=191,
            split=SPLIT,
            eligibility=str(ELIGIBILITY),
            python="/home/cs1095/.conda/envs/dinov3/bin/python",
            encoder_revisions={
                mode: revision
                for mode, revision in REVISIONS.items()
                if mode in (*MODES, *encoders)
            },
            evaluation_starts=starts,
            training_seeds=training_seeds,
        ),
        baseline=dict(per_scenario=data, macro=macro),
        swap_cue=dict(
            per_scenario=paired,
            macro={
                mode: {
                    condition: mean_rates(
                        [row[mode][condition] for row in paired.values()]
                    )
                    for condition in ("original", "swapped")
                }
                for mode in SWAP_MODES
            },
            note="Both conditions use the baseline's 50 qualified target starts. Swapped foils can fall outside the allowlist. The both-assets-qualified subset is reported separately.",
            paired_pose_tolerances=dict(
                position_cm=0.02, rotation_degrees=0.15, hand_state="exact"
            ),
        ),
        expert_reference_cpu=experts,
        cpu_preflight=read(PREFLIGHT),
        preflight_approval=approval,
        vision_necessity=dict(
            macro_babyview_minus_blind=difference(macro["babyview"], macro["blind"]),
            macro_babyview_minus_random=difference(macro["babyview"], macro["random"]),
            per_scenario={
                sc: dict(
                    babyview_minus_blind=difference(row["babyview"], row["blind"]),
                    babyview_minus_random=difference(row["babyview"], row["random"]),
                )
                for sc, row in data.items()
            },
        ),
        sanity_gates=gates,
        all_visual_gates_passed=all(
            gates[key]["passed"]
            for key in ("babyview_over_blind", "cue_grounding", "headroom")
        ),
        all_gates_passed=passed,
        task_7_recommendation=dict(
            action="Proceed with the full matrix."
            if passed
            else "Hold the full matrix pending a clean gate.",
            updates=DEFAULT_UPDATES,
            budgets=[5, 10, 25, 50, 100],
            encoders=encoders,
        ),
    )
    write_json(OUT / "report.json", result)
    with TemporaryDirectory(dir=OUT) as temp:
        path = Path(temp) / "summary.md"
        path.write_text(summary(result))
        path.replace(OUT / "summary.md")
    print(summary(result), flush=True)


def worker_provenance():
    manifest = DEMOS / "manifest.json"
    if not manifest.is_file():
        return []
    manifest_sha256 = digest(manifest)
    return [
        row
        for row in map(read, sorted((OUT / "work").glob("*-completed.json")))
        if row.get("demo_manifest_sha256") == manifest_sha256
        and row.get("action_head") == ACTION_HEAD
        and row.get("updates") == DEFAULT_UPDATES
        and all(
            row["renderer"] == ("NullRHI" if mode in NONVISUAL else "Vulkan")
            for mode in row["modes"]
        )
        and (
            row["renderer"] == "NullRHI"
            or GPU_MODELS.get(row["partition"], "unrecognized GPU") in row["gpu"]
        )
    ]


def completed_workers():
    return {
        (row["scenario"], mode) for row in worker_provenance() for mode in row["modes"]
    }


def recover(partition="gpu"):
    """Retry incomplete stages once after the initial Slurm graph terminates."""
    if all(
        path.is_file()
        for path in (DEMOS / "manifest.json", OUT / "report.json", OUT / "summary.md")
    ):
        return
    root = PROJECT.parents[1]
    script = Path(__file__).with_suffix(".sbatch")
    account, gres = GPU_REQUESTS[partition]
    gpu_resources = (
        ["--constraint=nomig", "-t01:01:00", "--time-min=00:45:00"]
        if partition == "gpu"
        else [f"--partition={partition}", "-t01:01:00", "--time-min=00:45:00"]
    )

    def submit(phase, indices, resources, dependencies=()):
        if not indices:
            return None
        args = [
            "sbatch",
            "--parsable",
            "-A",
            account if phase in ("demos", "gpu") else "brenden",
            "-N1",
            "-n1",
            "--export=NONE",
            "--requeue",
            "--kill-on-invalid-dep=yes",
            f"--array={','.join(map(str, indices))}",
            f"--job-name=v2a-retry-{phase}",
            f"--output={OUT / 'logs' / ('retry-' + phase + '-%A_%a.log')}",
            *resources,
        ]
        if dependencies:
            args.append("--dependency=afterok:" + ":".join(dependencies))
        job = (
            subprocess.check_output([*args, str(script), phase], cwd=root, text=True)
            .split(";")[0]
            .strip()
        )
        print(f"Submitted {phase} retry {job} for array indices {indices}", flush=True)
        return job

    coverage = completed_workers()
    missing_visual = [
        i
        for i, (mode, sc) in enumerate(
            (mode, sc) for mode in MODES if mode not in NONVISUAL for sc in SCENARIOS
        )
        if (sc, mode) not in coverage
    ]
    missing_cpu = [
        i
        for i, sc in enumerate(SCENARIOS)
        if any((sc, mode) not in coverage for mode in NONVISUAL)
    ]
    missing_expert = [
        i
        for i, sc in enumerate(SCENARIOS)
        if not (OUT / "work/expert" / f"{sc}.json").is_file()
    ]
    resources = [
        *gpu_resources,
        f"--gres=gpu:{gres}:1",
        "-c6",
        "--mem=22G",
    ]
    dependencies = []
    if not (DEMOS / "manifest.json").is_file():
        approved_preflight()
        parity_evidence(partition)
        collected = {row["scenario"] for row in collection_provenance()}
        demos_job = submit(
            "demos",
            [i for i, sc in enumerate(SCENARIOS) if sc not in collected],
            resources,
        )
        verifier = submit(
            "manifest",
            [0],
            ["-c8", "--mem=12G", "-t00:30:00"],
            [demos_job] if demos_job else [],
        )
        dependencies = [verifier]
    visual = submit("gpu", missing_visual, resources, dependencies)
    cpu = submit("cpu", missing_cpu, ["-c3", "--mem=12G", "-t01:01:00"], dependencies)
    expert_job = submit("expert", missing_expert, ["-c2", "--mem=8G", "-t00:20:00"])
    submit(
        "report",
        [0],
        ["-c2", "--mem=8G", "-t00:20:00"],
        [*dependencies, *(job for job in (visual, cpu, expert_job) if job)],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    task = subs.add_parser("worker")
    task.add_argument("scenario", choices=SCENARIOS)
    task.add_argument("modes", nargs="+", choices=MODES)
    task.add_argument("--worker", required=True)
    task.add_argument("--preflight", action="store_true")
    task.add_argument("--updates", type=int, default=DEFAULT_UPDATES)
    add_head_arguments(task)
    reference = subs.add_parser("expert")
    reference.add_argument("scenario", choices=SCENARIOS)
    reference.add_argument("--worker", required=True)
    subs.add_parser("manifest")
    subs.add_parser("collection-preflight")
    evidence = subs.add_parser("collection-evidence")
    evidence.add_argument("scenario", choices=SCENARIOS)
    evidence.add_argument("log", type=Path)
    evidence.add_argument("--worker", required=True)
    parity = subs.add_parser("parity")
    parity.add_argument("--worker", required=True)
    subs.add_parser("gpu-adapter")
    controls = subs.add_parser("preflight")
    controls.add_argument("--updates", type=int, default=DEFAULT_UPDATES)
    controls.add_argument("--output", type=Path, default=OUT / "cpu_preflight.json")
    add_head_arguments(controls)
    subs.add_parser("report")
    retry = subs.add_parser("recover")
    retry.add_argument("--partition", choices=GPU_MODELS, default="gpu")
    a = parser.parse_args()
    if a.command == "worker":
        worker(
            a.scenario,
            a.modes,
            a.worker,
            preflight=a.preflight,
            config={key: getattr(a, key) for key in ACTION_HEAD},
            updates=a.updates,
        )
    elif a.command == "expert":
        expert(a.scenario, a.worker)
    elif a.command == "manifest":
        manifest()
    elif a.command == "collection-preflight":
        print(json.dumps(approved_preflight()))
    elif a.command == "collection-evidence":
        write_json(
            OUT / "work" / f"{a.worker}-collection.json",
            dict(
                scenario=a.scenario, log=str(a.log), **simulator_evidence(a.log, True)
            ),
        )
    elif a.command == "parity":
        probe_parity(a.worker)
    elif a.command == "gpu-adapter":
        print(vulkan_adapter())
    elif a.command == "preflight":
        result = preflight_result(
            config={key: getattr(a, key) for key in ACTION_HEAD}, updates=a.updates
        )
        write_json(a.output, result)
        print(json.dumps(dict(macro=result["macro"], gates=result["gates"]), indent=2))
    elif a.command == "report":
        report()
    else:
        recover(a.partition)


if __name__ == "__main__":
    main()
