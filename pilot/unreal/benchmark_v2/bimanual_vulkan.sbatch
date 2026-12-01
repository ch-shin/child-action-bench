#!/usr/bin/env bash
#SBATCH --job-name=v2b-bimanual-vulkan
#SBATCH --partition=ailab
#SBATCH --account=ailab-c-brenden
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=40G
#SBATCH --time=00:20:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2
#SBATCH --output=pilot/unreal/results/v2b_bimanual/logs/vulkan-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$PWD/pilot/unreal/results/v2b_bimanual/runtime/vulkan/cache"
mkdir -p "$XDG_CACHE_HOME"
if [[ -z "${FFMPEG:-}" ]]; then
    bundled_ffmpeg=/scratch/gpfs/BRENDEN/changho/.task10-python/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2
    if [[ -x "$bundled_ffmpeg" ]]; then
        export FFMPEG="$bundled_ffmpeg"
    fi
fi
display=$((SLURM_JOB_ID % 30000 + 100))
exec xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- bash -euc '
        python=/home/cs1095/.conda/envs/dinov3/bin/python
        adapter=$("$python" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        CHILD_ASSIGNED_GPU_UUID=GPU-$("$python" -B -c "from pilot.unreal.benchmark_v2.sanity_v2a import assigned_gpu_uuid; print(assigned_gpu_uuid())")
        export CHILD_ASSIGNED_GPU_UUID
        export CHILD_BENCH_FLAGS="-graphicsadapter=$adapter -norhithread"
        exec "$python" -B -u -m pilot.unreal.benchmark_v2.verify_bimanual_v2b vulkan
    '
