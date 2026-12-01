#!/usr/bin/env bash
#SBATCH --job-name=v2b-bimanual-build
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=00:25:00
#SBATCH --output=pilot/unreal/results/v2b_bimanual/logs/build-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
project="$PWD/pilot/unreal/ChildReach.uproject"
bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development \
    "-Project=$project" "-MaxParallelActions=$SLURM_CPUS_PER_TASK" -WaitMutex
