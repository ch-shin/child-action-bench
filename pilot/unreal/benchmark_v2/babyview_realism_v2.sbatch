#!/bin/bash
#SBATCH --job-name=babyview-realism-hd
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
project="$PWD/pilot/unreal"
out="$project/results/v2b_realism_v2"
core="${AUDIT_CORE_PROJECT:?Set the frozen Core v2a project path}"
runtime="$out/runtime/${AUDIT_RUN_ID:-$SLURM_JOB_ID}"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export AUDIT_RUNTIME="$runtime"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export PYTHONPATH="/scratch/gpfs/BRENDEN/changho/.task10-python${PYTHONPATH:+:$PYTHONPATH}"
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_CACHE="$HF_HOME/hub"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
export HF_HUB_DISABLE_PROGRESS_BARS=1 PYTHONWARNINGS=ignore
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache" MPLCONFIGDIR="$runtime/mpl"
mkdir -p "$XDG_CACHE_HOME"
CHILD_VULKAN_RENDER_FLAGS=$(jq -er 'select(.renderer == "Vulkan" and .exact_physics_parity and .capture_verified and .partition == "ailab" and .gpu == "NVIDIA H200") | .render_flags' "$project/results/sanity_v2a/work/vulkan-parity-ailab.json")
export CHILD_VULKAN_RENDER_FLAGS
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
display=$((SLURM_JOB_ID % 30000 + 100))
xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" \
    --ro-bind "$(dirname "$core")" "$(dirname "$core")" \
    --ro-bind "$project" "$project" --bind "$out" "$out" \
    --setenv UE-LocalDataCachePath "$runtime/ddc" \
    -- bash -euc '
        CHILD_VULKAN_ADAPTER=$("$1" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_VULKAN_ADAPTER
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$CHILD_VULKAN_ADAPTER $CHILD_VULKAN_RENDER_FLAGS"
        exec "$1" -B -u -m pilot.unreal.benchmark_v2.babyview_realism_v2 capture "$2"
    ' _ "$python" "$core"
exec "$python" -B -u -m pilot.unreal.benchmark_v2.babyview_realism_v2 measure
