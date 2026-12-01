#!/bin/bash
#SBATCH --job-name=v2b-multistep
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=40G
#SBATCH --time=00:15:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
out="$project/results/v2b_multistep"
runtime="$out/runtime/${SLURM_JOB_ID:?}"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
mkdir -p "$runtime"
sha256sum --check <<SUM
9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $project/Binaries/Linux/libUnrealEditor-ChildReach.so
SUM
if [[ ${1:-} == nullrhi ]]; then
    shift
    exec bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" \
        --ro-bind "$project" "$project" --bind "$out" "$out" \
        -- "$python" -B -u -m pilot.unreal.benchmark_v2.verify_multistep_v2b "$@"
fi

export PYTHONPATH="${TASK10_VIDEO_DEPS:-/scratch/gpfs/BRENDEN/changho/.task10-python}${PYTHONPATH:+:$PYTHONPATH}"
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache"
mkdir -p "$XDG_CACHE_HOME"
display=$((SLURM_JOB_ID % 30000 + 100))
exec xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" \
    --ro-bind "$project" "$project" --bind "$out" "$out" \
    -- bash -euc '
        adapter=$("$1" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        exec "$1" -B -u -m pilot.unreal.benchmark_v2.verify_multistep_v2b "$2" \
            --vulkan-flags="-graphicsadapter=$adapter -norhithread"
    ' _ "$python" "$out/vulkan.json"
