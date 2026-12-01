#!/bin/bash
set -euo pipefail

root="$SLURM_SUBMIT_DIR"
cd "$root"
project="$root/pilot/unreal"
out="$project/results/sanity_v2a"
data="$project/benchmark_data/v2a"
eligibility="$project/results/core_v2a_freeze/qualification_train.json"
python=/home/cs1095/.conda/envs/dinov3/bin/python
scenarios=(floor/reach floor/lift floor/push floor/open highchair/reach highchair/lift highchair/push highchair/open)
index="$SLURM_ARRAY_TASK_ID"
phase="$1"
scenario="${scenarios[index % 8]}"
worker="${phase}-${SLURM_ARRAY_JOB_ID}-${index}"
runtime="$out/work/$worker"

unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_CACHE="$HF_HOME/hub" HUGGINGFACE_HUB_CACHE="$HF_HOME/hub"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export XDG_CACHE_HOME="$runtime/cache"
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
mkdir -p "$XDG_CACHE_HOME"

run=(bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- "$python" -B -u)
if [[ "$phase" == demos || "$phase" == gpu || "$phase" == parity ]]; then
    case "$SLURM_JOB_PARTITION" in
        gpu|pli|ailab) ;;
        *) exit 2 ;;
    esac
    if [[ "$phase" == demos ]]; then
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a collection-preflight
    fi
    if [[ "$phase" == parity ]]; then
        render_flags="${2:-}"
    elif [[ "$SLURM_JOB_PARTITION" != gpu ]]; then
        render_flags=$(jq -er 'select(.exact_physics_parity and .capture_verified) | .render_flags' "$out/work/vulkan-parity-$SLURM_JOB_PARTITION.json")
    else
        render_flags=''
    fi
    case "$render_flags" in
        ''|-norhithread|-onethread) ;;
        *) exit 2 ;;
    esac
    export CHILD_VULKAN_RENDER_FLAGS="$render_flags"
    export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
    export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
    nvidia-smi --query-gpu=name,uuid,driver_version,pci.bus_id,memory.total --format=csv
    display=$((SLURM_JOB_ID % 30000 + 100))
    run=(xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' "${run[@]}")
    CHILD_VULKAN_ADAPTER=$("${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
    export CHILD_VULKAN_ADAPTER
    export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$CHILD_VULKAN_ADAPTER $render_flags"
fi

collect() {
    sha256sum --check --status <<SUM
9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $project/Binaries/Linux/libUnrealEditor-ChildReach.so
ea4d8825ead31d81ec13569d792f6889a2c90c2400b111b6ae115f057876a5c5  $eligibility
SUM
    local log="$out/logs/$worker-demos-unreal.log"
    "${run[@]}" -m pilot.unreal.benchmark_v2.demonstrations "$data/demos" \
        --eligibility "$eligibility" --balance-assets --scenarios "$scenario" --per-scenario 100 \
        --audit "$out/work/demos-$SLURM_ARRAY_JOB_ID-$index-collection.jsonl" --log "$log"
    "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a collection-evidence "$scenario" "$log" --worker "$worker"
}

case "$phase" in
    demos)
        collect
        ;;
    cpu)
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a worker "$scenario" state blind --worker "$worker"
        ;;
    cpu-preflight)
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a worker "$scenario" state blind --worker "$worker" --preflight "${@:2}"
        ;;
    gpu)
        test -f "$data/demos/manifest.json"
        modes=(rgb random babyview)
        if [[ "${2:-}" != all ]]; then
            modes=("${modes[index / 8]}")
        fi
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a worker "$scenario" "${modes[@]}" --worker "$worker"
        ;;
    parity)
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a parity --worker "$worker"
        ;;
    expert)
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a expert "$scenario" --worker "$worker"
        ;;
    manifest)
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a manifest
        ;;
    report)
        "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a report
        ;;
    recover)
        "$python" -B -u -m pilot.unreal.benchmark_v2.sanity_v2a recover "${@:2}"
        ;;
    *)
        exit 2
        ;;
esac
