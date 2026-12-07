#!/bin/bash
#SBATCH --job-name=cpv3-probe
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-medium
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i21g2,della-i22g[1-3],della-i23g2,della-i24g3
#SBATCH --output=/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified/pilot/unreal/results/probes/_slurm/probe_%A_%a.out
#SBATCH --error=/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified/pilot/unreal/results/probes/_slurm/probe_%A_%a.err

set -euo pipefail

WORKTREE="${CHILDPLAY_WORKTREE:-/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified}"
DATASET="${DATASET:-$WORKTREE/pilot/unreal/results/v3_dataset}"
OUT_DIR="${OUT_DIR:-$WORKTREE/pilot/unreal/results/probes/p01_attentive_falsification}"
SCENARIOS="${SCENARIOS:-floor/lift highchair/pour floor/bimanual_lift}"
MODES="${MODES:-state babyview blind}"
BUDGETS="${BUDGETS:-25 100}"
SEEDS="${SEEDS:-0}"
SPLITS="${SPLITS:-novel_start instance_test}"
EVAL_EPS="${EVAL_EPS:-20}"
CAMERA="${CAMERA:-head}"
GRID_SIZE="${GRID_SIZE:-14}"
HEAD_TYPE="${HEAD_TYPE:-attentive}"
UPDATES="${UPDATES:-1600}"
NUM_SHARDS="${NUM_SHARDS:-${SLURM_ARRAY_TASK_COUNT:-1}}"
SHARD_IDX="${SLURM_ARRAY_TASK_ID:-0}"

cd "$WORKTREE"
runtime="$OUT_DIR/_runtime/job_${SLURM_JOB_ID:-0}_s${SHARD_IDX}"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export HF_HUB_CACHE=/scratch/gpfs/BRENDEN/huggingface/hub
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES"
export SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache"
export TMPDIR="$runtime/tmp"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CHILD_BENCH_FLAGS="-DDC=InstalledNoZenLocalFallback -LocalDataCachePath=$WORKTREE/pilot/unreal/DerivedDataCache -Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
mkdir -p "$XDG_CACHE_HOME" "$TMPDIR" "$runtime/shaders" "$runtime/Reach" "$OUT_DIR"
# Stagger shard startup slightly to avoid simultaneous Unreal DDC lock contention on shared nodes.
sleep $((SHARD_IDX * 3))

display=$(((SLURM_JOB_ID + SHARD_IDX * 37) % 30000 + 100))
exec bwrap --ro-bind / / --dev-bind /dev /dev --bind "$WORKTREE" "$WORKTREE" --bind "$DATASET" "$DATASET" --bind "$OUT_DIR" "$OUT_DIR" --tmpfs /tmp \
    --ro-bind "$UE_ROOT" "$UE_ROOT" --ro-bind "$HF_HUB_CACHE" "$HF_HUB_CACHE" -- \
    xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bash -euc '
        CHILD_VULKAN_ADAPTER=$("$1" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_VULKAN_ADAPTER
        # shellcheck disable=SC2206
        scs=(${4}); mds=(${5}); bds=(${6}); sds=(${7}); sps=(${8})
        exec "$1" -B -u -m pilot.unreal.benchmark_v2.attentive_probe \
            --dataset "$2" \
            --out "$3" \
            --scenarios "${scs[@]}" \
            --modes "${mds[@]}" \
            --budgets "${bds[@]}" \
            --seeds "${sds[@]}" \
            --splits "${sps[@]}" \
            --eval-episodes "$9" \
            --camera "${10}" \
            --grid-size "${11}" \
            --head-type "${12}" \
            --updates "${13}" \
            --shard-index "${14}" \
            --num-shards "${15}"
    ' _ "$python" "$DATASET" "$OUT_DIR" "$SCENARIOS" "$MODES" "$BUDGETS" "$SEEDS" "$SPLITS" "$EVAL_EPS" "$CAMERA" "$GRID_SIZE" "$HEAD_TYPE" "$UPDATES" "$SHARD_IDX" "$NUM_SHARDS"
