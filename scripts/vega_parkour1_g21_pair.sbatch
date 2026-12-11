#!/bin/bash
#SBATCH --job-name=md-p1-pair
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=06:00:00
#SBATCH --output=logs/md-p1-pair-%j.out

set -euo pipefail
repo=$(cd "${SLURM_SUBMIT_DIR:?}" && pwd -P)
campaign="$repo/results/md_astra_campaign"
snapshot="$campaign/source.FWffbO0X"
g21="$campaign/parkour_pick_place_1/job_52686782_6_codex_astra/gen_21"
runtime=${FARO_VEGA_RUNTIME:-"$repo/../vega-faro-runtime"}
archive=${FARO_VEGA_ENV_ARCHIVE:-"$HOME/workspace/contact_tamp_llm_20261028/bootstrap/ct-env-vega.tar.gz"}
installed=${FARO_VEGA_PREFIX:-"$HOME/ct-env"}
scratch=$(mktemp -d "${WORKDIR:?}/md-p1-pair.XXXXXXXX")
output="$repo/results/diagnostics/parkour1_g21_${SLURM_JOB_ID:?}"
experiment=${1:-full}
arms=(floor table)
case "$experiment" in
    full) driver=parkour1_g21_pair.py; driver_args=() ;;
    prefixes)
        endpoint=${SLURM_ARRAY_TASK_ID:?submit with --array=16,18,20,21}
        case "$endpoint" in 16|18|20|21) ;; *) echo "Unexpected prefix endpoint: $endpoint" >&2; exit 2 ;; esac
        driver=parkour1_g21_prefix.py
        driver_args=("$endpoint")
        previous="$repo/results/diagnostics/parkour1_g21_53038794"
        output="$repo/results/diagnostics/parkour1_prefix_${SLURM_ARRAY_JOB_ID:?}/mode_$endpoint"
        ;;
    pose)
        driver=parkour1_g21_pose.py
        driver_args=()
        previous="$repo/results/diagnostics/parkour1_g21_53038794"
        output="$repo/results/diagnostics/parkour1_pose_${SLURM_JOB_ID:?}"
        ;;
    descent)
        driver=parkour1_g21_pose.py
        driver_args=()
        arms=(start_side target_side)
        previous="$repo/results/diagnostics/parkour1_g21_53038794"
        output="$repo/results/diagnostics/parkour1_descent_${SLURM_JOB_ID:?}"
        ;;
    placement)
        driver=parkour1_g21_placement.py
        driver_args=()
        arms=(target_side)
        previous="$repo/results/diagnostics/parkour1_descent_53111509"
        output="$repo/results/diagnostics/parkour1_placement_${SLURM_JOB_ID:?}"
        ;;
    no_goal)
        driver=parkour1_g21_no_goal.py
        driver_args=()
        arms=(target_side)
        previous="$repo/results/diagnostics/parkour1_placement_53134145"
        output="$repo/results/diagnostics/parkour1_no_goal_${SLURM_JOB_ID:?}"
        ;;
    single_goal)
        driver=parkour1_g21_single_goal.py
        driver_args=()
        arms=(box_only pelvis_only)
        previous="$repo/results/diagnostics/parkour1_no_goal_53143957"
        output="$repo/results/diagnostics/parkour1_single_goal_${SLURM_JOB_ID:?}"
        ;;
    clutter_to)
        driver=clutter_to_restart.py
        driver_args=("$campaign/move_through_clutter/job_52686782_5_codex_astra")
        arms=(paired)
        output="$repo/results/diagnostics/clutter_to_restart_${SLURM_JOB_ID:?}"
        ;;
    goal_path)
        driver=parkour1_goal_path.py
        driver_args=()
        arms=(direct staged)
        previous="$repo/results/diagnostics/parkour1_single_goal_53146966"
        output="$repo/results/diagnostics/parkour1_goal_path_${SLURM_JOB_ID:?}"
        ;;
    *) echo "Unknown Parkour experiment: $experiment" >&2; exit 2 ;;
esac
if (( ${SLURM_RESTART_COUNT:-0} > 0 )); then output+="_r$SLURM_RESTART_COUNT"; fi
inputs="$output/inputs"
mkdir -p "$inputs" "$scratch/src" "$scratch/app" "$scratch/env"
echo "Result directory: $output"
(cd "$snapshot" && sha256sum -c sha256.txt)
cp "$snapshot/sha256.txt" "$inputs/source_sha256.txt"
cp "$repo/scripts/$driver" "$inputs/"
if [[ "$experiment" == clutter_to ]]; then
    [[ -d "${driver_args[0]}" ]]
elif [[ "$experiment" != full ]]; then
    cmp "$previous/inputs/source_sha256.txt" "$inputs/source_sha256.txt"
    if [[ "$experiment" == goal_path ]]; then
        cp "$previous/inputs/table.json" "$previous/inputs/parkour1_g21_placement.py" \
            "$previous/pelvis_only/trajectory.pkl" "$inputs/"
    elif [[ "$experiment" == single_goal ]]; then
        cp "$previous/inputs/table.json" "$previous/inputs/parkour1_g21_placement.py" \
            "$previous/target_side/mode26_trajectory.pkl" "$inputs/"
    elif [[ "$experiment" == no_goal ]]; then
        cp "$previous/inputs/table.json" "$previous/inputs/parkour1_descent.patch" \
            "$previous/inputs/parkour1_g21_placement.py" "$previous/target_side/mode21_trajectory.pkl" "$inputs/"
    elif [[ "$experiment" == placement ]]; then
        cp "$previous/inputs/table.json" "$previous/inputs/parkour1_descent.patch" "$inputs/"
        cp "$previous/target_side/mode20_trajectory.npz" "$inputs/"
    elif [[ "$experiment" == descent ]]; then
        cp "$previous/table/gen_21/input_contacts.json" "$inputs/table.json"
        cp "$repo/scripts/parkour1_descent.patch" "$inputs/"
    else
        for arm in floor table; do
            cp "$previous/$arm/gen_21/input_contacts.json" "$inputs/$arm.json"
        done
    fi
else
    cp "$g21/main.py" "$inputs/parkour_g21.py"
python3 - "$g21/results/extra.json" "$inputs/historical_contacts.json" <<'PY'
from pathlib import Path
import json, sys
Path(sys.argv[2]).write_text(json.dumps(json.loads(Path(sys.argv[1]).read_text())["contact_mode_seq"]))
PY
fi

tar -xzf "$snapshot/source.tar.gz" -C "$scratch/src"
tar -xzf "$archive" -C "$scratch/env"
tar -xzf "$runtime/faro-support.tar.gz" -C "$scratch"
tar -xzf "$runtime/motiondisco-app.tar.gz" -C "$scratch/app"
cp "$installed/lib/libmotiondisco_geometry.so" "$scratch/env/lib/"
export ACADOS_SOURCE_DIR="$scratch/acados" CONDA_PREFIX="$scratch/env"
export PATH="$CONDA_PREFIX/bin:$PATH"
export LD_LIBRARY_PATH="$CONDA_PREFIX/lib:$ACADOS_SOURCE_DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$inputs:$scratch/src:$scratch/src/examples/loco_manipulation:$scratch/src/submodules/faro/src:$scratch/app:$scratch/python:$ACADOS_SOURCE_DIR/interfaces/acados_template"
export MOTO_CXX_COMPILER="$HOME/.local/bin/faro-moto-cxx" MOTO_EIGEN_INCLUDE_DIR="$installed/include/eigen3"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MOTO_SYNC_CODEGEN=1
export PYTHONNOUSERSITE=1 PYTHONUNBUFFERED=1 MUJOCO_GL=egl MPLBACKEND=Agg
export MOTIONDISCO_SOLVER_DEVICE=geometry MOTIONDISCO_PERFORMANCE=1 MOTIONDISCO_JOB_ID="$SLURM_JOB_ID"
export MOTIONDISCO_SEED=42 PYTHONHASHSEED=42 SHINKA_IK_MAX_NUM_NODES=50 SHINKA_EVAL_BUDGET_S=1500
export SHINKA_LOCOMANIP_SCENE=motiondisco.parkour_pick_place_1 SHINKA_LOCOMANIP_IC=default
export SHINKA_DISABLE_TO=1 SHINKA_KSO_ATTEMPTS=3 SHINKA_KSO_PREFIX_ATTEMPTS=4 SHINKA_KSO_PROBES=2
export SHINKA_KSO_WALK=bisect SHINKA_KSO_BUCKET=10 SHINKA_KSO_PAD=start SHINKA_KSO_WARM_START=1
if [[ "$experiment" == placement || "$experiment" == goal_path ]]; then
    export SHINKA_DISABLE_TO=0 SHINKA_TO_WARM_START=pose SHINKA_TO_N_JOB=1
fi

if [[ "$experiment" == clutter_to ]]; then
    export SHINKA_LOCOMANIP_SCENE=motiondisco.move_through_clutter SHINKA_DISABLE_TO=0
    export SHINKA_TO_WARM_START=0 SHINKA_TO_N_JOB=1
fi

# Separate processes and cold codegen directories, on the same GPU and CPU allocation.
status=0
for arm in "${arms[@]}"; do
    if [[ "$arm" == target_side ]]; then
        # Only the node-local snapshot is edited, after the reference arm exits.
        patch --batch --fuzz=0 -p1 -d "$scratch/src" < "$inputs/parkour1_descent.patch"
    fi
    mkdir "$scratch/$arm"
    cd "$scratch/$arm"
    echo "Evaluating $arm on $(hostname)"
    "$scratch/src/scripts/with_faro_solver.sh" "$CONDA_PREFIX" "$CONDA_PREFIX/bin/python" \
        "$inputs/$driver" "$arm" "$output" "${driver_args[@]}" || status=1
done
exit "$status"
