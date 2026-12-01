#!/usr/bin/env bash
set -euo pipefail
dir=$(cd "$(dirname "$0")" && pwd)
engine=${1:-${UE_ROOT:-"$dir/../../../egogen/external/unreal/UE_5.8.3"}}
if [[ ! -x "$engine/Engine/Binaries/Linux/UnrealEditor" ]]; then
    echo "Missing UnrealEditor under $engine. Pass the extracted Linux engine directory as the first argument." >&2
    exit 2
fi
engine=$(cd "$engine" && pwd)
build="$engine/Engine/Build/BatchFiles/Linux/Build.sh"
editor="$engine/Engine/Binaries/Linux/UnrealEditor"
project="$dir/ChildReach.uproject"
jobs=${REACH_BUILD_JOBS:-8}
case "${2:-}" in
    ""|--geometry) ;;
    --package) : "${3:?Pass the output directory for the packaged Linux application}" ;;
    *) echo "Usage: $0 [ENGINE] [--geometry | --package DEST]" >&2; exit 2 ;;
esac
bash "$build" ChildReachEditor Linux Development "-Project=$project" "-MaxParallelActions=$jobs" -WaitMutex
"$editor" "$project" -run=pythonscript "-script=$dir/make_materials.py" -unattended -nop4 -nosound -nullrhi -stdout -FullStdOutLogOutput
if [[ "${2:-}" = --package ]]; then
    dest=${3:?Pass the output directory for the packaged Linux application}
    mkdir -p "$dest"
    dest=$(cd "$dest" && pwd)
    bash "$engine/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun "-project=$project" \
        -platform=Linux -clientconfig=Development -build -cook -map=/Engine/Maps/Entry \
        -stage -pak -package -archive "-archivedirectory=$dest" "-ubtargs=-MaxParallelActions=$jobs" -unattended -nop4 -utf8output
    exit
fi
flags=(-RenderOffscreen -vulkan)
output=${REACH_OUTPUT:-"$dir/Saved/Reach"}
if [[ "${2:-}" = --geometry ]]; then
    flags=(-nullrhi -ReachGeometryControl)
    output=${REACH_OUTPUT:-"$dir/Saved/ReachGeometry"}
fi
mkdir -p "$output"
output=$(cd "$output" && pwd)
for mode in static adaptive replay high; do
    "$editor" "$project" '/Engine/Maps/Entry?game=/Script/ChildReach.ChildReachMode' -game "${flags[@]}" -nosound -unattended -NoSplash -stdout -FullStdOutLogOutput \
        -usefixedtimestep -fps=30 -ResX=384 -ResY=288 "-ReachMode=$mode" "-ReachOutput=$output"
done
python3 "$dir/check_episodes.py" "$output"
