#!/bin/bash
set -euo pipefail

cd "$SLURM_SUBMIT_DIR"
project="$PWD/pilot/unreal"
out="$project/results/sanity_v2a_cuefix"
python=/home/cs1095/.conda/envs/dinov3/bin/python

[[ "$SLURM_JOB_PARTITION" == ailab && "$SLURM_JOB_ACCOUNT" == ailab-c-brenden ]]
test -s "$out/cue_localization_probe.json"
unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_CACHE="$HF_HOME/hub" HUGGINGFACE_HUB_CACHE="$HF_HOME/hub"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export CHILD_VULKAN_RENDER_FLAGS
CHILD_VULKAN_RENDER_FLAGS=$(jq -er 'select(.exact_physics_parity and .capture_verified and .partition == "ailab") | .render_flags' "$project/results/sanity_v2a/work/vulkan-parity-ailab.json")
case "$CHILD_VULKAN_RENDER_FLAGS" in
    ''|-norhithread|-onethread) ;;
    *) exit 2 ;;
esac
refresh=()
if [[ "${1:-}" == refresh ]]; then
    refresh=(--refresh-first-original)
    shift
fi
run_shard() (
    local shard="$1"
    local worker="gpu-${SLURM_ARRAY_JOB_ID}-$shard"
    local runtime="$out/work/$worker"
    local display=$(((SLURM_JOB_ID + 101 * shard) % 30000 + 100))
    local run=(
        xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset'
        bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- "$python" -B -u
    )
    export XDG_CACHE_HOME="$runtime/cache"
    mkdir -p "$XDG_CACHE_HOME"
    CHILD_VULKAN_ADAPTER=$("${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
    export CHILD_VULKAN_ADAPTER
    export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach -graphicsadapter=$CHILD_VULKAN_ADAPTER $CHILD_VULKAN_RENDER_FLAGS"
    "${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a_cuefix worker "$shard" "$worker" "${refresh[@]}"
)

if (($# == 0)); then
    run_shard "$SLURM_ARRAY_TASK_ID"
else
    # Each array entry can run several independent shards on its assigned H200.
    groups=("$@")
    IFS=, read -ra shards <<< "${groups[SLURM_ARRAY_TASK_ID]}"
    pids=()
    for shard in "${shards[@]}"; do
        run_shard "$shard" > "$out/logs/gpu-${SLURM_ARRAY_JOB_ID}_shard-$shard.log" 2>&1 &
        pids+=("$!")
    done
    result=0
    for pid in "${pids[@]}"; do
        wait "$pid" || result=1
    done
    exit "$result"
fi
