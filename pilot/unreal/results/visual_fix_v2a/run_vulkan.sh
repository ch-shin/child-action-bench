#!/bin/bash
set -euo pipefail
out="$PWD/pilot/unreal/results/visual_fix_v2a"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES"
export SDL_VIDEODRIVER=x11
export XDG_CACHE_HOME="$out/runtime/cache_${SLURM_JOB_ID}"
export DISPLAY=:$((SLURM_JOB_ID % 30000 + 100))
export PYTHONPATH="$PWD"
export OPENBLAS_NUM_THREADS=1
mkdir -p "$XDG_CACHE_HOME"
Xvfb "$DISPLAY" -screen 0 1024x768x24 -nolisten tcp -noreset -ac >"$out/logs/xvfb-${SLURM_JOB_ID}.log" 2>&1 &
xvfb_pid=$!
trap 'kill "$xvfb_pid" 2>/dev/null || true' EXIT
for i in {1..30}; do
    if xdpyinfo >/dev/null 2>&1; then break; fi
    sleep 1
done
nvidia-smi --query-gpu=name,driver_version,pci.bus_id --format=csv

verify() {
    bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" --setenv VISUAL_FIX_ENGINE_RO 1 -- \
        ../egogen/.venv/bin/python -B -u "$out/verify.py" "$@"
}

case "$1" in
    audit-set)
        verify stationary "$2" "$3" &
        first=$!
        verify stationary "$3" "$4" &
        second=$!
        status=0
        wait "$first" || status=1
        wait "$second" || status=1
        exit "$status"
        ;;
    motion-set)
        verify motion
        verify motion-depth
        ;;
    *) verify "$@" ;;
esac
