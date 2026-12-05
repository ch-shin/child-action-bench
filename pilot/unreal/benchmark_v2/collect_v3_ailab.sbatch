#!/bin/bash
#SBATCH --job-name=cpv3-gen
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-medium
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=40G
#SBATCH --time=04:00:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2,della-i23g2
#SBATCH --output=/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified/pilot/unreal/results/v3_dataset/_slurm/cpv3_%A_%a.out
#SBATCH --error=/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified/pilot/unreal/results/v3_dataset/_slurm/cpv3_%A_%a.err

set -euo pipefail

WORKTREE="${CHILDPLAY_WORKTREE:-/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified}"
OUT_DIR="${OUT_DIR:-$WORKTREE/pilot/unreal/results/v3_dataset}"
SPLIT="${SPLIT:-train}"
EPS_PER_SCENARIO="${EPS_PER_SCENARIO:-100}"
ROOM_MODE="${ROOM_MODE:-homes_pro}"
CAMERA="${CAMERA:-both}"
FINISH="${FINISH:-familiar}"
SCENARIOS="${SCENARIOS:-}"
NUM_SHARDS="${NUM_SHARDS:-${SLURM_ARRAY_TASK_COUNT:-1}}"
SHARD_IDX="${SLURM_ARRAY_TASK_ID:-0}"

cd "$WORKTREE"
runtime="$OUT_DIR/_runtime/job_${SLURM_JOB_ID:-0}_s${SHARD_IDX}"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES"
export SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache"
export TMPDIR="$runtime/tmp"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CHILD_BENCH_FLAGS="-DDC=InstalledNoZenLocalFallback -LocalDataCachePath=$WORKTREE/pilot/unreal/DerivedDataCache -Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
mkdir -p "$XDG_CACHE_HOME" "$TMPDIR" "$runtime/shaders" "$runtime/Reach" "$OUT_DIR/_slurm"

display=$(((SLURM_JOB_ID + SHARD_IDX * 37) % 30000 + 100))
exec bwrap --ro-bind / / --dev-bind /dev /dev --bind "$WORKTREE" "$WORKTREE" --bind "$OUT_DIR" "$OUT_DIR" --tmpfs /tmp \
    --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bash -euc '
        CHILD_VULKAN_ADAPTER=$("$1" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_VULKAN_ADAPTER
        extra=()
        if [ -n "${9:-}" ]; then
            # shellcheck disable=SC2206
            extra=(--scenarios ${9})
        fi
        exec "$1" -B -u -m pilot.unreal.benchmark_v2.collect_v3_dataset \
            --out "$2" \
            --split "$3" \
            --episodes-per-scenario "$4" \
            --room-mode "$5" \
            --camera "$6" \
            --finish "$7" \
            --shard-index "$8" \
            --num-shards "${10}" \
            "${extra[@]}"
    ' _ "$python" "$OUT_DIR" "$SPLIT" "$EPS_PER_SCENARIO" "$ROOM_MODE" "$CAMERA" "$FINISH" "$SHARD_IDX" "$SCENARIOS" "$NUM_SHARDS"
