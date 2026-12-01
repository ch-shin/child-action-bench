#!/usr/bin/env bash
#SBATCH --job-name=v2b-bimanual-null
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=00:25:00
#SBATCH --output=pilot/unreal/results/v2b_bimanual/logs/null-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
out="$PWD/pilot/unreal/results/v2b_bimanual"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- \
    /home/cs1095/.conda/envs/dinov3/bin/python -B -u \
    -m pilot.unreal.benchmark_v2.verify_bimanual_v2b null \
    --frozen-project "$out/runtime/frozen/ChildReach.uproject" "$@"
