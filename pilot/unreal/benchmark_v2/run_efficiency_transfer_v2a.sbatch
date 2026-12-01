#!/bin/bash
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
out="$project/results/efficiency_transfer_v2a"
python=/home/cs1095/.conda/envs/dinov3/bin/python
module=pilot.unreal.benchmark_v2.run_efficiency_transfer_v2a
stage="${1:?Set the Task 8 stage}"
shift

unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_CACHE="$HF_HOME/hub" HUGGINGFACE_HUB_CACHE="$HF_HOME/hub"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3

sha256sum --check <<SUM
9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $project/Binaries/Linux/libUnrealEditor-ChildReach.so
6d44727dfed517530ff1fe7918b804717c0eb7167b9a5b0af41fc3deb32ff896  $project/Config/DefaultEngine.ini
cc5ee1f0442b779f6f750ed2b19c9fcb203dead6fd07973c8d9c062483922837  $project/Content/PlayV2/floor.bin
SUM

run_simulator() (
    local label="$1" visual="$2" slot="$3"
    shift 3
    local runtime="$out/runtime/$label"
    local run=(
        bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT"
        --ro-bind "$project/benchmark_data/v2a" "$project/benchmark_data/v2a"
        -- "$python" -B -u
    )
    export XDG_CACHE_HOME="$runtime/cache"
    export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
    mkdir -p "$XDG_CACHE_HOME" || exit
    if [[ "$visual" == gpu ]]; then
        local display=$(((SLURM_JOB_ID + 101 * slot) % 30000 + 100))
        export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
        export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
        run=(xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' "${run[@]}")
        CHILD_VULKAN_ADAPTER=$("${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter) || exit
        export CHILD_VULKAN_ADAPTER
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$CHILD_VULKAN_ADAPTER $CHILD_VULKAN_RENDER_FLAGS"
    fi
    "${run[@]}" -m "$module" "$@"
)

verified_flags() {
    jq -er 'select(.exact_physics_parity and .capture_verified and .partition == "ailab") | .render_flags' \
        "$project/results/sanity_v2a/work/vulkan-parity-ailab.json"
}

case "$stage" in
    cache-missing|probes-full)
        exec "$python" -B -u -m "$module" "$stage" "$@"
        ;;
    fit-gpu|fit-cpu)
        exec "$python" -B -u -m "$module" fit "$1" "${SLURM_ARRAY_TASK_ID:?}"
        ;;
    rollouts-8d|rollouts-8ab|rollouts-cpu-transfer|rollouts-cpu-efficiency)
        plan="${1:?Specify rollout plan}"
        row="${SLURM_ARRAY_TASK_ID:?}"
        count=$(jq -er --argjson row "$row" '.[$row] | length | select(. > 0)' "$plan")
        hardware=cpu
        if [[ "$stage" == rollouts-8d || "$stage" == rollouts-8ab ]]; then
            hardware=gpu
            export CHILD_VULKAN_RENDER_FLAGS
            CHILD_VULKAN_RENDER_FLAGS=$(verified_flags)
        fi
        pids=()
        for ((slot=0; slot<count; slot++)); do
            if (( slot > 0 )); then sleep 8; fi
            label="$SLURM_JOB_ID-$slot"
            run_simulator "$label" "$hardware" "$slot" rollout "$plan" "$row" "$slot" \
                > "$out/logs/rollout-$label.log" 2>&1 &
            pids+=("$!")
        done
        status=0
        for pid in "${pids[@]}"; do wait "$pid" || status=1; done
        exit "$status"
        ;;
    finish)
        exec "$python" -B -u -m "$module" finish "$@"
        ;;
    *) exit 2 ;;
esac
