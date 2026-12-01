#!/bin/bash
#SBATCH --job-name=v2b-locomotion-vulkan
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=40G
#SBATCH --time=00:20:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
runtime="$PWD/pilot/unreal/results/v2b_locomotion/runtime/visual-$SLURM_JOB_ID"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export PYTHONPATH="/scratch/gpfs/BRENDEN/changho/.task10-python${PYTHONPATH:+:$PYTHONPATH}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export TMPDIR="$runtime/tmp" XDG_CACHE_HOME="$runtime/cache"
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
mkdir -p "$TMPDIR" "$XDG_CACHE_HOME"
display=$((SLURM_JOB_ID % 30000 + 100))
exec xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- bash -euc '
        python=/home/cs1095/.conda/envs/dinov3/bin/python
        adapter=$("$python" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_BENCH_FLAGS="-graphicsadapter=$adapter -norhithread"
        exec "$python" -B -u -m pilot.unreal.benchmark_v2.visual_locomotion_v2b
    '
