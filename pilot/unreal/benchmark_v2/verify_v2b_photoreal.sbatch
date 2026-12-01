#!/bin/bash
#SBATCH --job-name=v2b-photoreal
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
out="$PWD/pilot/unreal/results/v2b_photoreal_assets"
runtime="$out/runtime/gpu-$SLURM_JOB_ID"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache" TMPDIR="$runtime/tmp"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CHILD_BENCH_FLAGS="-DDC=InstalledNoZenLocalFallback -LocalDataCachePath=$PWD/pilot/unreal/DerivedDataCache -Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
mkdir -p "$XDG_CACHE_HOME" "$TMPDIR"

display=$((SLURM_JOB_ID % 30000 + 100))
exec bwrap --ro-bind / / --dev-bind /dev /dev --bind "$PWD" "$PWD" --tmpfs /tmp \
    --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bash -euc '
        CHILD_VULKAN_ADAPTER=$("$1" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_VULKAN_ADAPTER
        exec "$1" -B -u -m pilot.unreal.benchmark_v2.verify_v2b_photoreal "$2" "$3"
    ' _ "$python" "$runtime" "$out/runtime/frozen/ChildReach.uproject"
