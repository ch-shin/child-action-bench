#!/bin/bash
#SBATCH --account=brenden
#SBATCH --partition=cpu
#SBATCH --qos=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=00:25:00

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
project="$PWD/pilot/unreal"
frozen="$project/results/v2b_photoreal_assets/runtime/frozen"
if [[ ! -e "$frozen/ChildReach.uproject" ]]; then
    binary="$project/Binaries/Linux/libUnrealEditor-ChildReach.so"
    sha256sum --check <<<"9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $binary"
    mkdir -p "$frozen/Binaries/Linux"
    cp -p "$binary" "$project/Binaries/Linux/UnrealEditor.modules" "$frozen/Binaries/Linux/"
    ln -s "$project/Content" "$frozen/Content"
    ln -s "$project/Config" "$frozen/Config"
    cp "$project/ChildReach.uproject" "$frozen/"
fi
export V2B_RUNTIME="$project/results/v2b_photoreal_assets/runtime/cpu-$SLURM_JOB_ID"
python=/scratch/gpfs/BRENDEN/changho/egogen/.venv/bin/python
mkdir -p "$V2B_RUNTIME/tmp" "$V2B_RUNTIME/config" "$V2B_RUNTIME/dotnet"
export TMPDIR="$V2B_RUNTIME/tmp"
export XDG_CACHE_HOME="$V2B_RUNTIME/cache"
export XDG_CONFIG_HOME="$V2B_RUNTIME/config" DOTNET_CLI_HOME="$V2B_RUNTIME/dotnet"
export OPENBLAS_NUM_THREADS=1
bwrap --ro-bind / / --dev-bind /dev /dev --bind "$PWD" "$PWD" --tmpfs /tmp \
    --ro-bind "$UE_ROOT" "$UE_ROOT" -- bash -euc '
    project=$1
    "$2" "$project/make_v2b_materials.py"
    bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development "-Project=$project/ChildReach.uproject" -MaxParallelActions=8 "-Log=$V2B_RUNTIME/ubt.log" -WaitMutex
    "$UE_ROOT/Engine/Binaries/Linux/UnrealEditor-Cmd" "$project/ChildReach.uproject" \
        -run=pythonscript "-script=$project/make_v2b_materials.py" -nullrhi -unattended -nosplash -nop4 \
        -DDC=InstalledNoZenLocalFallback "-LocalDataCachePath=$project/DerivedDataCache" \
        "-UserDir=$V2B_RUNTIME" "-abslog=$V2B_RUNTIME/import.log"
    test "$(find "$project/Content/PlayV2/Surfaces" -name "*.uasset" | wc -l)" = 24
' _ "$project" "$python"
