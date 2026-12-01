#!/bin/bash
#SBATCH --job-name=v2b-chaos-qualify
#SBATCH --account=brenden
#SBATCH --partition=cpu
#SBATCH --qos=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=00:25:00

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
project="$PWD/pilot/unreal"
out="$project/results/v2b_new_skills"
runtime="$out/runtime/qualify-$SLURM_JOB_ID"
mkdir -p "$runtime/tmp"
export TMPDIR="$runtime/tmp" XDG_CACHE_HOME="$runtime/cache"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export CHILD_BENCH_FLAGS="-Multiprocess -UserDir=$runtime -ShaderWorkingDir=$runtime/shaders -ReachOutput=$runtime/Reach"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
exec bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    /home/cs1095/.conda/envs/dinov3/bin/python -B -u -m pilot.unreal.benchmark_v2.qualify_new_skills \
    "$out" --baseline "$out/runtime/baseline/ChildReach.uproject" "$@"
