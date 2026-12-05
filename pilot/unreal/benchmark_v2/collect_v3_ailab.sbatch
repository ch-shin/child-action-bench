#!/bin/bash
#SBATCH --job-name=childplay_v3_gen
#SBATCH --output=logs/childplay_v3_gen_%A_%a.out
#SBATCH --error=logs/childplay_v3_gen_%A_%a.err
#SBATCH --array=0-7
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --gres=gpu:1
#SBATCH --time=06:00:00

set -euo pipefail

# Override these env vars when launching on ailab:
WORKTREE="${CHILDPLAY_WORKTREE:-$(pwd)}"
UE_ROOT="${UE_ROOT:-/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3}"
PYTHON_BIN="${PYTHON_BIN:-/scratch/gpfs/BRENDEN/changho/egogen/.venv/bin/python}"
OUT_DIR="${OUT_DIR:-$WORKTREE/pilot/unreal/results/v3_dataset}"
SPLIT="${SPLIT:-train}"
EPS_PER_SCENARIO="${EPS_PER_SCENARIO:-25}"
NUM_SHARDS="${SLURM_ARRAY_TASK_COUNT:-8}"
SHARD_IDX="${SLURM_ARRAY_TASK_ID:-0}"

export UE_ROOT
export PYTHONPATH="$WORKTREE:${PYTHONPATH:-}"
export XDG_RUNTIME_DIR="/tmp/xdg-${USER}-${SLURM_JOB_ID:-0}-${SHARD_IDX}"
UE_TMP="/tmp/ue-v3-${USER}-${SLURM_JOB_ID:-0}-${SHARD_IDX}"
mkdir -p "$XDG_RUNTIME_DIR" "$UE_TMP/shaders" "$UE_TMP/Reach" "$(dirname "$OUT_DIR")/logs"

export CHILD_BENCH_FLAGS="${CHILD_BENCH_FLAGS:--Multiprocess -UserDir=$UE_TMP -ShaderWorkingDir=$UE_TMP/shaders -ReachOutput=$UE_TMP/Reach -graphicsadapter=0 -norhithread}"

cd "$WORKTREE"
"$PYTHON_BIN" -m pilot.unreal.benchmark_v2.collect_v3_dataset \
  --out "$OUT_DIR" \
  --split "$SPLIT" \
  --episodes-per-scenario "$EPS_PER_SCENARIO" \
  --room-mode homes_pro \
  --camera both \
  --finish familiar \
  --shard-index "$SHARD_IDX" \
  --num-shards "$NUM_SHARDS"
