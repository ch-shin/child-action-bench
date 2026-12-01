#!/bin/bash
#SBATCH --job-name=v2b-multimodal
#SBATCH --account=ailab-c-brenden
#SBATCH --partition=ailab
#SBATCH --gres=gpu:h200:1
#SBATCH --qos=gpu-short
#SBATCH --time=00:15:00
#SBATCH --exclude=della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i22g2
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --output=pilot/unreal/results/v2b_multimodal_api/logs/slurm-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
out="$PWD/pilot/unreal/results/v2b_multimodal_api"
runtime="$out/work/vulkan-$SLURM_JOB_ID"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$runtime/cache" XDG_CONFIG_HOME="$runtime/config"
export XDG_DATA_HOME="$runtime/data" XDG_STATE_HOME="$runtime/state" TMPDIR="$runtime/tmp"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$TMPDIR" "$runtime/ddc"
run=(bwrap --ro-bind / / --dev-bind /dev /dev --tmpfs /tmp --bind "$PWD" "$PWD"
     --ro-bind "$UE_ROOT" "$UE_ROOT" --setenv UE-LocalDataCachePath "$runtime/ddc"
     -- xvfb-run -a -f "$runtime/Xauthority" -s '-screen 0 1024x768x24 -nolisten tcp -noreset'
     "$python" -B -u)
adapter=$("${run[@]}" -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach -graphicsadapter=$adapter"
"${run[@]}" -m pilot.unreal.benchmark_v2.verify_multimodal
