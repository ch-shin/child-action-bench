#!/bin/bash
#SBATCH --job-name=v2b-chaos-visual
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=24G
#SBATCH --time=00:20:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
out="$project/results/v2b_new_skills"
runtime="$out/runtime/vulkan-$SLURM_JOB_ID"
mkdir -p "$runtime/tmp" "$runtime/cache"
export TMPDIR="$runtime/tmp" XDG_CACHE_HOME="$runtime/cache"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export PYTHONPATH="${TASK10_VIDEO_DEPS:-/scratch/gpfs/BRENDEN/changho/.task10-python}${PYTHONPATH:+:$PYTHONPATH}"
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export CHILD_VULKAN_RENDER_FLAGS=-norhithread
python=/home/cs1095/.conda/envs/dinov3/bin/python

exec xvfb-run -a -n "$((SLURM_JOB_ID % 30000 + 100))" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    bash -euc '
        python=$1
        CHILD_VULKAN_ADAPTER=$("$python" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_VULKAN_ADAPTER
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$CHILD_VULKAN_ADAPTER $CHILD_VULKAN_RENDER_FLAGS"
        exec "$python" -B -u -m pilot.unreal.benchmark_v2.render_new_skills "$2" "$3"
    ' _ "$python" "$out" "$runtime"
