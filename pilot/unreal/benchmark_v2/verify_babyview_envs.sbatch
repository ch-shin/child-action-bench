#!/bin/bash
#SBATCH --job-name=babyview-homes-vulkan
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=40G
#SBATCH --time=00:25:00

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
out="$project/results/babyview_envs_v2b"
runtime="$out/runtime/$SLURM_JOB_ID"
python=/home/cs1095/.conda/envs/dinov3/bin/python
parity="$project/results/sanity_v2a/work/vulkan-parity-ailab.json"

sha256sum --check <<SUM
9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $project/Binaries/Linux/libUnrealEditor-ChildReach.so
6d44727dfed517530ff1fe7918b804717c0eb7167b9a5b0af41fc3deb32ff896  $project/Config/DefaultEngine.ini
cc5ee1f0442b779f6f750ed2b19c9fcb203dead6fd07973c8d9c062483922837  $project/Content/PlayV2/floor.bin
SUM

export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export PYTHONPATH="${TASK10_VIDEO_DEPS:-/scratch/gpfs/BRENDEN/changho/.task10-python}${PYTHONPATH:+:$PYTHONPATH}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache"
mkdir -p "$XDG_CACHE_HOME" "$out/logs"
CHILD_VULKAN_RENDER_FLAGS=$(jq -er 'select(.renderer == "Vulkan" and .exact_physics_parity and .capture_verified and .partition == "ailab" and .gpu == "NVIDIA H200") | .render_flags' "$parity")
export CHILD_VULKAN_RENDER_FLAGS
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
export BABYVIEW_AUDIT_RUNTIME="$runtime"

display=$((SLURM_JOB_ID % 30000 + 100))
exec xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" \
    --ro-bind "$project" "$project" --bind "$out" "$out" \
    -- bash -euc '
        python=$1
        CHILD_VULKAN_ADAPTER=$("$python" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$CHILD_VULKAN_ADAPTER $CHILD_VULKAN_RENDER_FLAGS"
        exec "$python" -B -u -m pilot.unreal.benchmark_v2.verify_babyview_envs
    ' _ "$python"
