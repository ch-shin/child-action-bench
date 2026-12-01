#!/bin/bash
#SBATCH --account=brenden
#SBATCH --partition=cpu
#SBATCH --qos=short
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=00:25:00
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
project="$PWD/pilot/unreal"
runtime="$project/Intermediate/UnifiedRelease"
mkdir -p "$runtime"/{tmp,config,dotnet,cache,uba}
export TMPDIR="$runtime/tmp" XDG_CACHE_HOME="$runtime/cache"
export XDG_CONFIG_HOME="$runtime/config" DOTNET_CLI_HOME="$runtime/dotnet"
bwrap --ro-bind / / --dev-bind /dev /dev --bind "$project" "$project" --tmpfs /tmp \
    --bind "$runtime/uba" "$HOME/.epic/UnrealBuildAccelerator" --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development \
    "-Project=$project/ChildReach.uproject" -NoUBA -NoUBALocal -MaxParallelActions=16 "-Log=$runtime/ubt.log" -WaitMutex
sha256sum "$project/Binaries/Linux/libUnrealEditor-ChildReach.so"
