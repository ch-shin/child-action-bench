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
runtime="$project/results/babyview_homes_pro_v2b/runtime"
frozen="$runtime/core"
if [[ ! -e "$frozen/ChildReach.uproject" ]]; then
    core_project="${CORE_V2A_PROJECT:-$PWD/../../child-action-bench/pilot/unreal}"
    binary="$core_project/Binaries/Linux/libUnrealEditor-ChildReach.so"
    sha256sum --check --status <<<"9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $binary"
    mkdir -p "$frozen/Binaries/Linux"
    cp -p "$binary" "$core_project/Binaries/Linux/UnrealEditor.modules" "$frozen/Binaries/Linux/"
    ln -s "$project/Content" "$project/Config" "$frozen/"
    cp "$project/ChildReach.uproject" "$frozen/"
fi
mkdir -p "$runtime"/{tmp,config,dotnet,cache,uba}
export TMPDIR="$runtime/tmp" XDG_CACHE_HOME="$runtime/cache"
export XDG_CONFIG_HOME="$runtime/config" DOTNET_CLI_HOME="$runtime/dotnet"
bwrap --ro-bind / / --dev-bind /dev /dev --bind "$project" "$project" --tmpfs /tmp \
    --bind "$runtime/uba" "$HOME/.epic/UnrealBuildAccelerator" --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development \
    "-Project=$project/ChildReach.uproject" -NoUBA -NoUBALocal -MaxParallelActions=16 "-Log=$runtime/ubt.log" -WaitMutex
