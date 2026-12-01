#!/bin/bash
#SBATCH --job-name=hybrid-buffers
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=00:15:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
runtime="${1:?Provide an absolute capture directory}"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p "$XDG_CACHE_HOME"
sha256sum --check <<SUM
9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $project/Binaries/Linux/libUnrealEditor-ChildReach.so
SUM
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach -norhithread"
xvfb-run -a -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" --ro-bind "$project" "$project" \
    -- bash -euc '
        adapter=$("$1" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$adapter"
        exec "$1" -B -u -m pilot.unreal.benchmark_v2.verify_hybrid_buffers capture "$2"
    ' _ "$python" "$runtime"
