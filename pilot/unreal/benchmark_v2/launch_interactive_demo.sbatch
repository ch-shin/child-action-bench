#!/bin/bash
#SBATCH --job-name=childplay-studio
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=40G
#SBATCH --time=02:00:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
out="$project/results/demo_videos_v2a"
runtime="$out/runtime/studio-$SLURM_JOB_ID"
python=/home/cs1095/.conda/envs/dinov3/bin/python
parity="$project/results/sanity_v2a/work/vulkan-parity-ailab.json"

unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_CACHE="$HF_HOME/hub" HUGGINGFACE_HUB_CACHE="$HF_HOME/hub"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export PYTHONPATH="${TASK10_VIDEO_DEPS:-/scratch/gpfs/BRENDEN/changho/.task10-python}${PYTHONPATH:+:$PYTHONPATH}"

sha256sum --check <<SUM
9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $project/Binaries/Linux/libUnrealEditor-ChildReach.so
6d44727dfed517530ff1fe7918b804717c0eb7167b9a5b0af41fc3deb32ff896  $project/Config/DefaultEngine.ini
cc5ee1f0442b779f6f750ed2b19c9fcb203dead6fd07973c8d9c062483922837  $project/Content/PlayV2/floor.bin
SUM

CHILD_VULKAN_RENDER_FLAGS=$(jq -er 'select(.exact_physics_parity and .capture_verified and .partition == "ailab" and .gpu == "NVIDIA H200") | .render_flags' "$parity")
export CHILD_VULKAN_RENDER_FLAGS
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache"
mkdir -p "$XDG_CACHE_HOME"
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"

port=${CHILD_DEMO_PORT:-8765}
node=$(hostname -s)
printf 'ssh -N -L %s:%s:%s %s@della.princeton.edu\n' "$port" "$node" "$port" "$USER"
printf 'Open http://127.0.0.1:%s in your browser.\n' "$port"
export CHILD_DEMO_UNREAL_LOG="$runtime/unreal.log"
export CHILD_DEMO_PORT="$port"

display=$((SLURM_JOB_ID % 30000 + 100))
exec xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" \
    --ro-bind "$project" "$project" --bind "$out" "$out" \
    -- bash -euc '
        python=$1
        shift
        CHILD_VULKAN_ADAPTER=$("$python" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_VULKAN_ADAPTER
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$CHILD_VULKAN_ADAPTER $CHILD_VULKAN_RENDER_FLAGS"
        exec "$python" -B -u -m pilot.unreal.benchmark_v2.interactive_demo --live --host 0.0.0.0 --port "$CHILD_DEMO_PORT" "$@"
    ' _ "$python" "$@"
