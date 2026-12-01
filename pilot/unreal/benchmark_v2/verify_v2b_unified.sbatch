#!/bin/bash
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
runtime="$project/Intermediate/UnifiedRelease"
python=/home/cs1095/.conda/envs/dinov3/bin/python
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export XDG_CACHE_HOME="$runtime/cache-${SLURM_JOB_ID:?}"
mkdir -p "$XDG_CACHE_HOME"
sandbox=(bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" --)
module=pilot.unreal.benchmark_v2.verify_v2b_unified
if [[ "$1" == null ]]; then
    frozen="$runtime/frozen"
    core_project="${CORE_V2A_PROJECT:-$PWD/../../child-action-bench/pilot/unreal}"
    binary="$core_project/Binaries/Linux/libUnrealEditor-ChildReach.so"
    sha256sum --check --status <<<"9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde  $binary"
    mkdir -p "$frozen/Binaries/Linux"
    cp "$binary" "$core_project/Binaries/Linux/UnrealEditor.modules" "$frozen/Binaries/Linux/"
    for directory in Config Content; do
        [[ -e "$frozen/$directory" ]] || ln -s "$project/$directory" "$frozen/$directory"
    done
    cp "$project/ChildReach.uproject" "$frozen/"
    export PYTHONPATH="${CHILDPLAY_TEST_DEPS:-$runtime/python}${PYTHONPATH:+:$PYTHONPATH}"
    status=0
    "${sandbox[@]}" "$python" -B -u -m "$module" null || status=$?
    tests=(test_multimodal_api.py test_read_qa.py test_hybrid_export.py test_multistep.py tests/test_babyview_homes_pro.py)
    export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime/pytest -ShaderWorkingDir=$runtime/pytest/shaders"
    "${sandbox[@]}" "$python" -B -m pytest -q --junitxml="$runtime/pytest.xml" "${tests[@]/#/$project/benchmark_v2/}" || status=$?
    exit "$status"
fi

export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES" SDL_VIDEODRIVER=x11
export PYTHONPATH="/scratch/gpfs/BRENDEN/changho/.task10-python${PYTHONPATH:+:$PYTHONPATH}"
export FFMPEG="$("$python" -c 'from imageio_ffmpeg import get_ffmpeg_exe; print(get_ffmpeg_exe())')"
display=$((SLURM_JOB_ID % 30000 + 100))
exec xvfb-run -a -n "$display" -s '-screen 0 1024x768x24 -nolisten tcp -noreset' \
    "${sandbox[@]}" bash -euc '
        adapter=$("$1" -B -m pilot.unreal.benchmark_v2.sanity_v2a gpu-adapter)
        export CHILD_BENCH_FLAGS="-graphicsadapter=$adapter -norhithread"
        exec "$1" -B -u -m "$2" vulkan
    ' _ "$python" "$module"
