#!/bin/bash
#SBATCH --job-name=faro-bench
#SBATCH --mail-user=zy.xu@tum.de
#SBATCH --mail-type=BEGIN,END,FAIL
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=01:30:00
#SBATCH --output=logs/faro-bench-%j.out

# Submit from the MotionDisco repository root on the Vega login node.
set -euo pipefail
repo=$(cd "${SLURM_SUBMIT_DIR:?}" && pwd -P)
runtime=${FARO_VEGA_RUNTIME:-"$repo/../vega-faro-runtime"}
archive=${FARO_VEGA_ENV_ARCHIVE:-"$HOME/workspace/contact_tamp_llm_20261028/bootstrap/ct-env-vega.tar.gz"}
installed=${FARO_VEGA_PREFIX:-"$HOME/ct-env"}
scratch=$(mktemp -d "${WORKDIR:?}/faro-bench.XXXXXX")
entry=benchmark_faro_gpu.py
report=faro-benchmark
if [[ ${1:-} == throughput ]]; then
    shift
    entry=benchmark_faro_throughput.py
    report=faro-throughput
fi
result="$repo/reports/$report-${SLURM_JOB_ID:?}.json"

if [[ ! -f "$repo/scripts/$entry" ]]; then
    echo "Submit from the MotionDisco repository root." >&2
    exit 1
fi
printf 'Job %s on %s\nResults %s\n' "$SLURM_JOB_ID" "$(hostname)" "$result"
if [[ $entry == benchmark_faro_throughput.py ]]; then
    # Vega GPU nodes expose two hardware threads per physical core.
    python3 "$repo/scripts/$entry" --check-cores
fi
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader

# Stage the environment and current working tree on the job-local filesystem.
mkdir -p "$scratch/env" "$scratch/src" "$scratch/run" "$repo/reports"
tar -xzf "$archive" -C "$scratch/env"
tar -xzf "$runtime/faro-support.tar.gz" -C "$scratch"
cp "$installed/lib/libmotiondisco_cuda.so" "$installed/lib/libmotiondisco_geometry.so" "$scratch/env/lib/"
tar -C "$repo" --exclude=__pycache__ --exclude='*.pyc' -cf - \
    scripts/"$entry" scripts/with_faro_solver.sh \
    examples/loco_manipulation shinka submodules/faro/src | tar -xf - -C "$scratch/src"
if [[ -f "$runtime/g1-cache.tar.gz" ]]; then
    tar -xzf "$runtime/g1-cache.tar.gz" -C "$scratch/run"
fi

export CONDA_PREFIX="$scratch/env" ACADOS_SOURCE_DIR="$scratch/acados"
export PATH="$CONDA_PREFIX/bin:$PATH"
export LD_LIBRARY_PATH="$CONDA_PREFIX/lib:$ACADOS_SOURCE_DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$scratch/python:$scratch/src/examples/loco_manipulation:$scratch/src:$scratch/src/submodules/faro/src:$ACADOS_SOURCE_DIR/interfaces/acados_template"
export MOTO_CXX_COMPILER="${MOTO_CXX_COMPILER:-$HOME/.local/bin/faro-moto-cxx}"
export MOTO_EIGEN_INCLUDE_DIR="${MOTO_EIGEN_INCLUDE_DIR:-$installed/include/eigen3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 SHINKA_TO_N_JOB=1 MOTO_SYNC_CODEGEN=1
export MUJOCO_GL=egl MPLBACKEND=Agg PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1
if [[ $entry == benchmark_faro_gpu.py && $# == 0 ]]; then
    set -- --repeats 3 --nodes-per-mode 2 10 20 40
fi
cd "$scratch/run"
exec "$CONDA_PREFIX/bin/python" "$scratch/src/scripts/$entry" "$@" --output "$result"
