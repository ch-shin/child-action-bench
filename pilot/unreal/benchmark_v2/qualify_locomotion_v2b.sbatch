#!/bin/bash
#SBATCH --job-name=v2b-locomotion-null
#SBATCH --account=brenden
#SBATCH --partition=cpu
#SBATCH --qos=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=00:25:00
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
runtime="$PWD/pilot/unreal/results/v2b_locomotion/runtime"
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p "$runtime/tmp-$SLURM_JOB_ID"
export TMPDIR="$runtime/tmp-$SLURM_JOB_ID"
exec bwrap --dev-bind / / --ro-bind "$UE_ROOT" "$UE_ROOT" -- bash -euc '
    python=/home/cs1095/.conda/envs/dinov3/bin/python
    pids=()
    for split in train dev instance_test category_test; do
        "$python" -B -u -m pilot.unreal.benchmark_v2.qualify_locomotion_v2b "$split" &
        pids+=("$!")
    done
    status=0
    for pid in "${pids[@]}"; do
        wait "$pid" || status=1
    done
    (( status == 0 ))
    exec "$python" -B -m pilot.unreal.benchmark_v2.qualify_locomotion_v2b assemble
'
