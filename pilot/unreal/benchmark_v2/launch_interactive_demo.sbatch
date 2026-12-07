#!/bin/bash
#SBATCH --job-name=childplay-studio
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --qos=gpu-short
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=40G
#SBATCH --time=02:00:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i21g2,della-i22g[1-3],della-i23g2,della-i24g3

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
SHARED_ROOT="${CHILDPLAY_SHARED:-/scratch/gpfs/BRENDEN/datasets/child-action-bench}"
project="$PWD/pilot/unreal"
out="${OUT_DIR:-$project/results/interactive_demo}"
runtime="$out/runtime/studio-${SLURM_JOB_ID:-local}"
python="${PYTHON_BIN:-$(command -v python3 || command -v python)}"

unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HUB_CACHE="${HF_HUB_CACHE:-/scratch/gpfs/BRENDEN/huggingface/hub}"
export HUGGINGFACE_HUB_CACHE="$HF_HUB_CACHE"
export HF_HOME="${HF_HOME:-$runtime/hf_home}"
export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}" TRANSFORMERS_OFFLINE="${TRANSFORMERS_OFFLINE:-1}"
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export UE_ROOT="${UE_ROOT:-$SHARED_ROOT/UE_5.8.3}"

export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache"
mkdir -p "$XDG_CACHE_HOME" "$HF_HOME" "$runtime/shaders" "$runtime/Reach" "$out"
export CHILD_BENCH_FLAGS="-DDC=InstalledNoZenLocalFallback -LocalDataCachePath=$project/DerivedDataCache -Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"

port=${CHILD_DEMO_PORT:-8765}
node=$(hostname -s)
printf 'ssh -N -L %s:%s:%s %s@della.princeton.edu\n' "$port" "$node" "$port" "$USER"
printf 'Open http://127.0.0.1:%s in your browser.\n' "$port"
export CHILD_DEMO_UNREAL_LOG="$runtime/unreal.log"
export CHILD_DEMO_PORT="$port"

display=$((${SLURM_JOB_ID:-1} % 30000 + 100))
exec xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" \
    --ro-bind "$project" "$project" --bind "$out" "$out" \
    -- bash -euc '
        python=$1
        shift
        CHILD_VULKAN_ADAPTER=$("$python" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_VULKAN_ADAPTER
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$CHILD_VULKAN_ADAPTER"
        exec "$python" -B -u -m pilot.unreal.benchmark_v2.interactive_demo --live --host 0.0.0.0 --port "$CHILD_DEMO_PORT" "$@"
    ' _ "$python" "$@"
