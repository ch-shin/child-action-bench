#!/bin/bash
#SBATCH --job-name=v2a-7a
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=36G
#SBATCH --time=00:45:00

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
out="$project/results/factorial_v2a"
python=/home/cs1095/.conda/envs/dinov3/bin/python
module=pilot.unreal.benchmark_v2.run_factorial_v2a

unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_CACHE="$HF_HOME/hub" HUGGINGFACE_HUB_CACHE="$HF_HOME/hub"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3

case "${1:?Set the runner stage}" in
    cache)
        modes=(babyview web-dinov2 random)
        mode="${modes[SLURM_ARRAY_TASK_ID]}"
        "$python" -B -u -m "$module" cache "$mode"
        if [[ "$mode" == random ]]; then
            "$python" -B -u -m "$module" cache rgb
        fi
        ;;
    render)
        shift
        export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
        export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
        export CHILD_VULKAN_RENDER_FLAGS
        CHILD_VULKAN_RENDER_FLAGS=$(jq -er 'select(.exact_physics_parity and .capture_verified and .partition == "ailab") | .render_flags' "$project/results/sanity_v2a/work/vulkan-parity-ailab.json")
        case "$CHILD_VULKAN_RENDER_FLAGS" in
            ''|-norhithread|-onethread) ;;
            *) exit 2 ;;
        esac
        run_render() (
            local slot="$1"
            shift
            local label="${SLURM_JOB_ID}-${slot}"
            local runtime="$out/runtime/$label"
            local display=$(((SLURM_JOB_ID + 101 * slot) % 30000 + 100))
            local run=(
                xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset'
                bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- "$python" -B -u
            )
            export XDG_CACHE_HOME="$runtime/cache"
            mkdir -p "$XDG_CACHE_HOME"
            CHILD_VULKAN_ADAPTER=$("${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
            export CHILD_VULKAN_ADAPTER
            export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach -graphicsadapter=$CHILD_VULKAN_ADAPTER $CHILD_VULKAN_RENDER_FLAGS"
            "${run[@]}" -m "$module" "$@" --label "$label"
        )
        if [[ "$1" == video ]]; then
            run_render 0 "$@"
        else
            line=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" "${1:?Specify the shard plan}")
            read -r -a shards <<< "$line"
            (( ${#shards[@]} > 0 ))
            pids=()
            for index in "${!shards[@]}"; do
                run_render "$index" rollout "${shards[index]}" > "$out/logs/rollout-$SLURM_JOB_ID-$index.log" 2>&1 &
                pids+=("$!")
            done
            result=0
            for pid in "${pids[@]}"; do
                wait "$pid" || result=1
            done
            exit "$result"
        fi
        ;;
    fit)
        shift
        exec "$python" -B -u -m "$module" fit "${1:?Specify the training plan}" "$SLURM_ARRAY_TASK_ID"
        ;;
    analyze)
        exec "$python" -B -u -m "$module" analyze
        ;;
    finish)
        exec "$python" -B -u -m "$module" finish "${2:?Specify remaining retries}"
        ;;
    *)
        exit 2
        ;;
esac
