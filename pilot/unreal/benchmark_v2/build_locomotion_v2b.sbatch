#!/bin/bash
#SBATCH --job-name=v2b-locomotion-build
#SBATCH --account=brenden
#SBATCH --partition=cpu
#SBATCH --qos=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=00:25:00
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
root="$PWD"
project="$root/pilot/unreal/ChildReach.uproject"
runtime="$root/pilot/unreal/results/v2b_locomotion/runtime"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
mkdir -p "$runtime/tmp" "$runtime/build-home"/{.config,.cache,.local/share}
baseline="$runtime/baseline/pilot/unreal"
if [[ ! -f "$baseline/Binaries/Linux/libUnrealEditor-ChildReach.so" ]]; then
    frozen_sha=9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde
    sha256sum --check --status <<< "$frozen_sha  $root/pilot/unreal/Binaries/Linux/libUnrealEditor-ChildReach.so"
    mkdir -p "$baseline/benchmark_v2"
    cp -a "$root/pilot/unreal/"{Binaries,Config,Content,ChildReach.uproject} "$baseline/"
    for module in catalog expert; do
        git show "core-v2a-paper1:pilot/unreal/benchmark_v2/$module.py" > "$baseline/benchmark_v2/$module.py"
    done
fi
ulimit -c 0
exec bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" \
    --setenv HOME "$runtime/build-home" --setenv TMPDIR "$runtime/tmp" \
    --setenv XDG_CONFIG_HOME "$runtime/build-home/.config" \
    --setenv XDG_DATA_HOME "$runtime/build-home/.local/share" \
    --setenv XDG_CACHE_HOME "$runtime/build-home/.cache" -- \
    bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development \
    "-Project=$project" "-MaxParallelActions=$SLURM_CPUS_PER_TASK" -WaitMutex
