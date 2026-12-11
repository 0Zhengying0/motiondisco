#!/bin/bash
#SBATCH --job-name=md-refine
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=02:00:00
#SBATCH --array=0-1%2
#SBATCH --output=logs/md-refine-%A_%a.out
set -euo pipefail
repo=$(cd "${SLURM_SUBMIT_DIR:?}" && pwd -P)
snapshot=${1:?expected source directory}
inputs=${2:?expected frozen refinement scripts}
runtime="$repo/../vega-faro-runtime"
scratch=$(mktemp -d "${WORKDIR:?}/md-refine.XXXXXX")
mkdir -p "$scratch/src" "$scratch/env" "$scratch/app"
id="${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID}"
dest="$repo/results/diagnostics/refine_${id}"
mkdir "$dest"
(cd "$snapshot" && sha256sum -c sha256.txt)
(cd "$inputs" && sha256sum -c sha256.txt)
cp "$inputs/"*.py "$inputs/sha256.txt" "$dest/"
cp "$snapshot/sha256.txt" "$dest/source_sha256.txt"
tar -xzf "$snapshot/source.tar.gz" -C "$scratch/src"
tar -xzf "$HOME/workspace/contact_tamp_llm_20261028/bootstrap/ct-env-vega.tar.gz" -C "$scratch/env"
tar -xzf "$runtime/faro-support.tar.gz" -C "$scratch"
tar -xzf "$runtime/motiondisco-app.tar.gz" -C "$scratch/app"
export ACADOS_SOURCE_DIR="$scratch/acados" CONDA_PREFIX="$scratch/env"
export PATH="$CONDA_PREFIX/bin:$PATH"
export LD_LIBRARY_PATH="$CONDA_PREFIX/lib:$ACADOS_SOURCE_DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$dest:$scratch/src:$scratch/src/examples/loco_manipulation:$scratch/src/submodules/faro/src:$scratch/app:$scratch/python:$ACADOS_SOURCE_DIR/interfaces/acados_template"
export MOTO_CXX_COMPILER="$HOME/.local/bin/faro-moto-cxx" MOTO_EIGEN_INCLUDE_DIR="$HOME/ct-env/include/eigen3"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MOTO_SYNC_CODEGEN=1
export MOTIONDISCO_SOLVER_DEVICE=cpu MOTIONDISCO_SEED=42 PYTHONHASHSEED=42 PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1
export SHINKA_TO_N_JOB=2 SHINKA_KSO_BUCKET=10 SHINKA_KSO_PAD=start SHINKA_IK_MAX_NUM_NODES=50 SHINKA_TO_WARM_START=pose
case "$SLURM_ARRAY_TASK_ID" in
    0) name=banana; export SHINKA_LOCOMANIP_SCENE=motiondisco.banana_real ;;
    1) name=parkour; export SHINKA_LOCOMANIP_SCENE=motiondisco.parkour_pick_place_1 ;;
    2) name=parkour2; export SHINKA_LOCOMANIP_SCENE=motiondisco.parkour_pick_place_2 ;;
    *) exit 2 ;;
esac
cd "$scratch"
if [[ ${MOTIONDISCO_SEED_CODEGEN:-0} == 1 ]]; then
    # Moto stores each compiled function under its own generated-code hash.
    # This cache is built with the Vega toolchain. Other scene geometry still recompiles.
    mkdir -p prebuilt
    tar -xzf "$runtime/g1-cache.tar.gz" -C prebuilt
    scene_dir="moto_gen/${SHINKA_LOCOMANIP_SCENE//./_}"
    if [[ $name == parkour ]]; then scene_dir+=_tohard; fi
    mkdir -p "$scene_dir"
    cp -a prebuilt/moto_gen/example_scene_tohard/.moto_artifacts "$scene_dir/"
    if [[ $name == parkour2 ]]; then
        mkdir -p "${scene_dir}_tohard"
        cp -a prebuilt/moto_gen/example_scene_tohard/.moto_artifacts "${scene_dir}_tohard/"
    fi
    cache=${MOTIONDISCO_SCENE_CACHE:-}
    if [[ -n ${MOTIONDISCO_SCENE_CACHE_DIR:-} ]]; then
        cache="$MOTIONDISCO_SCENE_CACHE_DIR/${scene_dir##*/}.tar.gz"
    fi
    if [[ -n $cache ]]; then
        tar -xzf "$cache" -C "$scene_dir"
    fi
fi
echo "Evaluating $name"
"$CONDA_PREFIX/bin/python" "$dest/refine_contact_route.py" "$name" "$repo" "$dest"
