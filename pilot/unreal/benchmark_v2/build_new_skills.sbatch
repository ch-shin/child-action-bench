#!/bin/bash
#SBATCH --job-name=v2b-chaos-build
#SBATCH --account=brenden
#SBATCH --partition=cpu
#SBATCH --qos=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=00:25:00

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
runtime="$project/results/v2b_new_skills/runtime/build-$SLURM_JOB_ID"
mkdir -p "$runtime"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export DOTNET_CLI_HOME="$runtime" XDG_CACHE_HOME="$runtime" XDG_CONFIG_HOME="$runtime"
exec bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development \
    "-Project=$project/ChildReach.uproject" -MaxParallelActions=8 -WaitMutex "-Log=$runtime/ubt.log"
