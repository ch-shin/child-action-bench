#!/bin/bash
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
stage="${1:?Specify worker, visibility or build}"
runtime="$PWD/pilot/unreal/results/core_v2b_stationary_28/runtime/${SLURM_JOB_ID:?}"
export XDG_CACHE_HOME="$runtime/cache" XDG_CONFIG_HOME="$runtime/config"
export XDG_DATA_HOME="$runtime/data" TMPDIR="$runtime/tmp"
mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$TMPDIR"
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach -ddc=InstalledNoZenLocalFallback -LocalDataCachePath=$runtime/ddc -SharedDataCachePath=None"
sandbox=(bwrap --ro-bind / / --bind "$PWD" "$PWD" --bind "$TMPDIR" /tmp
         --dev-bind /dev /dev --ro-bind "$UE_ROOT" "$UE_ROOT" --)
python=(/home/cs1095/.conda/envs/dinov3/bin/python -B -u)
case "$stage" in
    worker)
        export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -benchmark"
        exec "${sandbox[@]}" "${python[@]}" -m pilot.unreal.benchmark_v2.qualify_core_v2b worker --rank "${SLURM_ARRAY_TASK_ID:?}" --label "$SLURM_JOB_ID"
        ;;
    visibility)
        export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
        export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
        export XAUTHORITY="$runtime/Xauthority"
        exec "${sandbox[@]}" xvfb-run -a -s '-screen 0 1024x768x24 -nolisten tcp -noreset' bash -c '
            adapter=$("$@" -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
            export CHILD_BENCH_FLAGS="$CHILD_BENCH_FLAGS -graphicsadapter=$adapter -norhithread"
            exec "$@" -m pilot.unreal.benchmark_v2.qualify_core_v2b visibility --label "$SLURM_JOB_ID"
        ' bash "${python[@]}"
        ;;
    build)
        mkdir -p "$runtime/uba"
        exec "${sandbox[@]:0:${#sandbox[@]}-1}" --bind "$runtime/uba" "$HOME/.epic/UnrealBuildAccelerator" -- \
            bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development \
            "-Project=$PWD/pilot/unreal/ChildReach.uproject" -MaxParallelActions=8 -WaitMutex \
            -NoUBA -NoUBALocal "-UBARootDir=$runtime/uba" "-Log=$runtime/ubt.log"
        ;;
esac
