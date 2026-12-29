#!/bin/bash
#SBATCH --job-name=astra-faro
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=08:00:00
#SBATCH --array=0-2,4-8%2
#SBATCH --no-requeue
#SBATCH --mail-type=NONE
set -euo pipefail
umask 077
export ASTRA_START=$(date +%s.%N)
repo=$(cd "${SLURM_SUBMIT_DIR:?}" && pwd -P)
run=${1:?run directory}
src="$run/source"
index=${SLURM_ARRAY_TASK_ID:-1}
IFS=$'\t' read -r scene unused description < <(sed -n "$((index+2))p" "$src/qwen_campaign.tsv")
if [[ ${2:-} == banana-* && "$scene" != motiondisco.banana_real ]]; then
    echo 'Banana jobs require --array=0' >&2
    exit 2
fi
out="$run/${scene#motiondisco.}"
mkdir "$out"
export ASTRA_DIR="$out" ASTRA_SCRATCH=$(mktemp -d "${WORKDIR:?}/free-faro.XXXXXX")
scratch="$ASTRA_SCRATCH"
id="${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_$index"
echo "Start $id $scene $ASTRA_START $out"
runtime="$repo/../vega-faro-runtime"
host_python=$(command -v python3)
sampler=
cleanup() {
    rc=$?
    trap - EXIT
    if [[ -n "$sampler" ]]; then kill "$sampler" 2>/dev/null || true; wait "$sampler" 2>/dev/null || true; fi
    printf '{"exit_code":%d,"start":%s,"end":%s}\n' "$rc" "$ASTRA_START" "$(date +%s.%N)" > "$out/exit.json"
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 143' TERM
unset ASTRA_BANANA_SEARCH
if [[ ${2:-} == probe ]]; then
    export MOTIONDISCO_SOLVER_DEVICE=cpu
else
    export MOTIONDISCO_SOLVER_DEVICE=geometry
    "$host_python" "$src/karolina_performance.py" sample "$out/gpu.jsonl" "$id" --interval 10 &
    sampler=$!
fi
(cd "$src" && sha256sum -c sha256.txt)
mkdir -p "$scratch"/{src,env,app,prebuilt,lab,gate,cli,bin,sqlite} "$out/turns"
export CODEX_SQLITE_HOME="$scratch/sqlite"
tar -xzf "$src/source.tar.gz" -C "$scratch/src"
unset OPENAI_API_KEY CODEX_API_KEY OPENAI_BASE_URL
if [[ ${2:-} != banana-refine ]]; then
    source "$scratch/src/scripts/vega_codex_env.sh" "$runtime" "$scratch"
    codex --version
fi
echo "Unpacking FARO at $(date -u)"
tar -xzf "$HOME/workspace/contact_tamp_llm_20261028/bootstrap/ct-env-vega.tar.gz" -C "$scratch/env"
tar -xzf "$runtime/faro-support.tar.gz" -C "$scratch"
tar -xzf "$runtime/motiondisco-app.tar.gz" -C "$scratch/app"
tar -xzf "$runtime/g1-cache.tar.gz" -C "$scratch/prebuilt"
cp "$HOME/ct-env/lib/libmotiondisco_geometry.so" "$scratch/env/lib/"
cp "$HOME/.local/bin/faro-moto-cxx" "$scratch/bin/"
sha256sum "$scratch/bin/faro-moto-cxx" "$scratch/env/lib/libmotiondisco_geometry.so" > "$out/runtime.sha256"
if [[ ${2:-} != banana-refine ]]; then sha256sum "$codex_package/codex" >> "$out/runtime.sha256"; fi
cache="${scene//./_}"
if [[ $index != 1 ]]; then cache+=_tohard; fi
for dir in gate lab; do
    mkdir -p "$scratch/$dir/moto_gen/$cache"
    cp -a "$scratch/prebuilt/moto_gen/example_scene_tohard/.moto_artifacts" "$scratch/$dir/moto_gen/$cache/"
done
for key in "${!SHINKA_@}"; do unset "$key"; done
export CONDA_PREFIX="$scratch/env" ACADOS_SOURCE_DIR="$scratch/acados"
export PATH="${codex_package:+$codex_package:}$CONDA_PREFIX/bin:$PATH"
export LD_LIBRARY_PATH="$CONDA_PREFIX/lib:$ACADOS_SOURCE_DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$scratch/src/scripts/astra_faro:$scratch/src/scripts:$scratch/app:$scratch/python:$scratch/src:$scratch/src/examples/loco_manipulation:$scratch/src/submodules/faro/src:$ACADOS_SOURCE_DIR/interfaces/acados_template"
export MOTO_CXX_COMPILER="$scratch/bin/faro-moto-cxx" MOTO_EIGEN_INCLUDE_DIR="$CONDA_PREFIX/include/eigen3"
if [[ ! -e "$MOTO_EIGEN_INCLUDE_DIR/Eigen/Core" ]]; then cp -a "$HOME/ct-env/include/eigen3" "$CONDA_PREFIX/include/"; fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 SHINKA_TO_N_JOB=2 MOTO_SYNC_CODEGEN=1
# Exact, variable horizons require acados code generation for each new length.
export ACADOS_EXT_FUN_COMPILE_FLAGS=-O0
export SHINKA_LOCOMANIP_SCENE="$scene" SHINKA_LOCOMANIP_IC=default SHINKA_LOCOMANIP_DESCRIPTION="$description"
export PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1 MUJOCO_GL=egl MPLBACKEND=Agg SHINKA_PRICING_MODE=offline
export MOTIONDISCO_JOB_ID="$id" MOTIONDISCO_PERFORMANCE=1 MOTIONDISCO_SEED=42 PYTHONHASHSEED=42
# No alternate, nonconverged iterate can replace the last one. The gate runs
# trajectory_check independently after TO convergence.
export SHINKA_TO_PHYSICAL_CHECK=0 SHINKA_KSO_LOAD_ROUTE=1 SHINKA_KSO_DESCENT_GOAL_HINT=1
cd "$scratch/gate"
echo "Runtime ready at $(date -u)"
args=("$CONDA_PREFIX/bin/python" "$scratch/src/scripts/astra_faro/runner.py")
if [[ ${2:-} == probe ]]; then
    "${args[@]}" --probe
else
    if [[ ${2:-} == banana-refine ]]; then
        export SHINKA_TO_TRACE=1
        args=("$CONDA_PREFIX/bin/python" "$scratch/src/scripts/astra_faro/banana_refine.py" "$src/banana/request.json" "$out")
    elif [[ ${2:-} == banana-search ]]; then
        export ASTRA_BANANA_SEARCH=1 SHINKA_TO_TRACE=1 SHINKA_TO_STALL_ITERS=120
        args+=(--banana-search "$src/banana_history.json")
    fi
    "$scratch/src/scripts/with_faro_solver.sh" "$CONDA_PREFIX" "${args[@]}"
fi
