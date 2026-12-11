#!/bin/bash
#SBATCH --job-name=md-astra
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=24:00:00
#SBATCH --array=0-8%1
#SBATCH --output=logs/md-astra-%A_%a.out
#SBATCH --mail-user=zy.xu@tum.de
#SBATCH --mail-type=BEGIN,END,FAIL

# Submit with scripts/submit_vega_astra.sh, which snapshots all nine scene inputs.
set -euo pipefail
repo=$(cd "${SLURM_SUBMIT_DIR:?}" && pwd -P)
snapshot=${1:?expected source snapshot from submit_vega_astra.sh}
score_mode=${MOTIONDISCO_ASTRA_SCORE_MODE:-legacy}
device=${MOTIONDISCO_SEARCH_DEVICE:-geometry}
case "$device" in cpu|geometry) ;; *) echo "Invalid device $device" >&2; exit 2 ;; esac
case "$score_mode" in
    legacy) campaign="$repo/results/md_astra_campaign" ;;
    strict_progress) campaign="$repo/results/md_astra_experiments/strict_progress" ;;
    *) echo "Unknown Astra experiment: $score_mode" >&2; exit 2 ;;
esac
if [[ ${SHINKA_PROMPT_STICKING_ONLY:-0} == 1 ]]; then
    [[ "$score_mode" == legacy ]] || { echo "The sticking-only control uses legacy scoring" >&2; exit 2; }
    campaign="$repo/results/md_astra_experiments/sticking_prompt"
fi
if [[ ${MOTIONDISCO_ROUTE_SEARCH:-0} == 1 ]]; then
    campaign="$repo/results/md_astra_experiments/route_search"
fi
runtime=${FARO_VEGA_RUNTIME:-"$repo/../vega-faro-runtime"}
archive=${FARO_VEGA_ENV_ARCHIVE:-"$HOME/workspace/contact_tamp_llm_20261028/bootstrap/ct-env-vega.tar.gz"}
installed=${FARO_VEGA_PREFIX:-"$HOME/ct-env"}
scratch=$(mktemp -d "${WORKDIR:?}/md-astra.XXXXXX")
mkdir -p "$scratch/src" "$scratch/env" "$scratch/app"
id="${SLURM_ARRAY_JOB_ID:?}_${SLURM_ARRAY_TASK_ID:?}"
if (( ${SLURM_RESTART_COUNT:-0} > 0 )); then id+="_r$SLURM_RESTART_COUNT"; fi
log="$repo/logs/md-astra-$id"
recorder="$repo/scripts/karolina_performance.py"
export MOTIONDISCO_JOB_ID="$id" MOTIONDISCO_PERFORMANCE=1
export SHINKA_CODEX_LOGIN_TIMEOUT=${SHINKA_CODEX_LOGIN_TIMEOUT:-120}
export MOTIONDISCO_SEED=${MOTIONDISCO_SEED:-42}
export MOTIONDISCO_SEED_SOURCE=campaign PYTHONHASHSEED="$MOTIONDISCO_SEED"
host_python=$(command -v python3)
sampler= server=
cleanup() {
    rc=$?
    trap - EXIT
    for pid in "$sampler" "$server"; do
        if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
    done
    "$host_python" "$recorder" end "$log.performance.jsonl" "$id" "$rc" || true
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
if [[ "$device" == geometry ]]; then
    "$host_python" "$recorder" sample "$log.gpu.jsonl" "$id" --interval 5 &
    sampler=$!
fi
(cd "$snapshot" && sha256sum -c sha256.txt)
tar -xzf "$snapshot/source.tar.gz" -C "$scratch/src"
row=$(sed -n "$((SLURM_ARRAY_TASK_ID+2))p" "$scratch/src/scripts/qwen_campaign.tsv")
IFS=$'\t' read -r scene nodes description <<< "$row"
[[ -n "$description" && "$nodes" =~ ^[1-9][0-9]*$ ]]
if [[ ${MOTIONDISCO_ROUTE_SEARCH:-0} == 1 ]]; then
    case "$scene" in
        motiondisco.parkour_pick_place_1|motiondisco.parkour_pick_place_2|motiondisco.banana_real) ;;
        *) echo "Unsupported route-search scene: $scene" >&2; exit 2 ;;
    esac
    nodes=${MOTIONDISCO_ROUTE_NODES:-$nodes}
    [[ "$nodes" =~ ^[1-9][0-9]*$ ]]
    if [[ ${MOTIONDISCO_SUPPORTED_SLIDE:-0} == 1 ]]; then
        [[ "$scene" == motiondisco.parkour_pick_place_1 ]]
        unset SHINKA_PROMPT_STICKING_ONLY
    else
        export SHINKA_PROMPT_STICKING_ONLY=1
    fi
    if [[ "$scene" != motiondisco.parkour_pick_place_2 ]]; then
        export SHINKA_KSO_LOAD_ROUTE=1 SHINKA_TO_WARM_START=pose
    fi
fi
if [[ -n ${MOTIONDISCO_REFERENCE_DIR:-} ]]; then
    export MOTIONDISCO_ROUTE_REFERENCE="$MOTIONDISCO_REFERENCE_DIR/${scene#motiondisco.}"
    (cd "$MOTIONDISCO_ROUTE_REFERENCE" && sha256sum -c sha256.txt)
    cp "$MOTIONDISCO_ROUTE_REFERENCE/initial.py" "$scratch/src/examples/loco_manipulation/initial_reference.py"
    campaign="$repo/results/md_astra_experiments/route_reference"
fi
result="$campaign/${scene#motiondisco.}/job_${id}_codex_astra"
if [[ ${MOTIONDISCO_REUSE_COMPLETED:-0} == 1 ]]; then
    export MOTIONDISCO_COMPLETED_ROUTES="$result"
fi
if [[ "$score_mode" == strict_progress && "$scene" == motiondisco.parkour_pick_place_* ]]; then
    export SHINKA_KSO_DESCENT_GOAL_HINT=1
fi
recorder="$scratch/src/scripts/karolina_performance.py"
"$host_python" "$recorder" start "$log.performance.jsonl" "$id" "$scene" "$nodes" \
    "$MOTIONDISCO_SEED" "$MOTIONDISCO_SEED_SOURCE" "$(<"$snapshot/motiondisco.commit")" "$(<"$snapshot/faro.commit")"
echo "Scene $scene, budget $nodes, source $snapshot, results $result"
source "$scratch/src/scripts/vega_codex_env.sh" "$runtime" "$scratch"
echo "Codex executable: $(command -v codex)"
codex --version
unset OPENAI_API_KEY CODEX_API_KEY OPENAI_BASE_URL
codex login status
tar -xzf "$archive" -C "$scratch/env"
tar -xzf "$runtime/faro-support.tar.gz" -C "$scratch"
tar -xzf "$runtime/motiondisco-app.tar.gz" -C "$scratch/app"
cp "$installed/lib/libmotiondisco_geometry.so" "$scratch/env/lib/"
export CONDA_PREFIX="$scratch/env" ACADOS_SOURCE_DIR="$scratch/acados"
export PATH="$codex_package:$CONDA_PREFIX/bin:$PATH"
export LD_LIBRARY_PATH="$CONDA_PREFIX/lib:$ACADOS_SOURCE_DIR/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$scratch/app:$scratch/python:$scratch/src:$scratch/src/examples/loco_manipulation:$scratch/src/submodules/faro/src:$ACADOS_SOURCE_DIR/interfaces/acados_template"
export MOTO_CXX_COMPILER="$HOME/.local/bin/faro-moto-cxx" MOTO_EIGEN_INCLUDE_DIR="$installed/include/eigen3"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 SHINKA_TO_N_JOB=1
export MOTO_SYNC_CODEGEN=1 SHINKA_IK_MAX_NUM_NODES=50 MOTIONDISCO_SOLVER_DEVICE="$device"
export PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1 MUJOCO_GL=egl MPLBACKEND=Agg SHINKA_PRICING_MODE=offline
export OLLAMA_MODELS="$runtime/ollama-models"
export OLLAMA_LOAD_TIMEOUT=10m
export OLLAMA_HOST="127.0.0.1:$((20000+SLURM_JOB_ID%30000))"
export NO_PROXY="localhost,127.0.0.1${NO_PROXY:+,$NO_PROXY}" no_proxy="localhost,127.0.0.1${no_proxy:+,$no_proxy}"
# A single local embedding service per allocation, separate from the remote Codex CLI.
ollama=${VEGA_OLLAMA_BIN:-/ceph/hpc/software/ollama/bin/ollama}
"$ollama" serve > "$log.ollama.log" 2>&1 &
server=$!
ready_deadline=$((SECONDS + 600))
until curl -fs --connect-timeout 2 --max-time 10 "http://$OLLAMA_HOST/api/tags" -o "$scratch/ollama-tags.json"; do
    if ! kill -0 "$server" 2>/dev/null; then
        echo "Ollama exited before serving /api/tags. See $log.ollama.log" >&2
        exit 1
    fi
    if (( SECONDS >= ready_deadline )); then
        echo "Ollama did not serve /api/tags within 10 minutes. See $log.ollama.log" >&2
        exit 1
    fi
    sleep 2
done
"$host_python" "$recorder" models "$log.performance.jsonl" "$id" < "$scratch/ollama-tags.json"
# Give a cold model time to load before curl closes the request.
curl -fsS --connect-timeout 5 --max-time 660 --retry 1 --retry-delay 5 \
    "http://$OLLAMA_HOST/v1/embeddings" -H 'Content-Type: application/json' \
    -d '{"model":"embeddinggemma","input":"embedding probe"}' -o "$scratch/embedding-probe.json"
"$host_python" -c 'import json,sys; assert len(json.load(sys.stdin)["data"][0]["embedding"]) == 768' < "$scratch/embedding-probe.json"
if [[ "$device" == geometry ]] && ! grep -q '"event": "gpu_sample"' "$log.gpu.jsonl"; then
    echo "Missing allocated-GPU telemetry. See $log.gpu.jsonl" >&2
    exit 1
fi
cd "$scratch/src"
if [[ ${MOTIONDISCO_SEED_CODEGEN:-0} == 1 ]]; then
    mkdir -p "$scratch/prebuilt"
    tar -xzf "$runtime/g1-cache.tar.gz" -C "$scratch/prebuilt"
    codegen="examples/loco_manipulation/moto_gen/${scene//./_}"
    if [[ "$scene" == motiondisco.parkour_pick_place_1 ]]; then codegen+=_tohard; fi
    mkdir -p "$codegen"
    cp -a "$scratch/prebuilt/moto_gen/example_scene_tohard/.moto_artifacts" "$codegen/"
    if [[ -n ${MOTIONDISCO_SCENE_CACHE:-} ]]; then
        tar -xzf "$MOTIONDISCO_SCENE_CACHE" -C "$codegen"
    fi
fi
proposals='[0.6,0.3,0.1]'
extra_search=()
if [[ ${MOTIONDISCO_ROUTE_SEARCH:-0} == 1 && "$scene" == motiondisco.parkour_pick_place_2 ]]; then
    # Short search: spend most of the budget on promising route variants.
    proposals='[0.85,0.15,0.0]'
    extra_search=(db_config.num_islands=1 db_config.exploitation_ratio=0.8)
fi
if [[ -n ${MOTIONDISCO_ROUTE_REFERENCE:-} ]]; then
    proposals='[0.9,0.1,0.0]'
    extra_search=(db_config.num_islands=1 db_config.exploitation_ratio=0.85
        evo_config.init_program_path=examples/loco_manipulation/initial_reference.py)
fi
"$scratch/src/scripts/with_faro_solver.sh" "$CONDA_PREFIX" "$CONDA_PREFIX/bin/python" \
    -c 'from shinka.cli.launch import main; main()' \
    task=loco_manipulation variant=codex_astra database=island_small evolution=small_budget cluster=local \
    "task.scene=$scene" "task.description=\"$description\"" "task.score_mode=$score_mode" \
    "evo_config.num_generations=$nodes" ++evo_config.max_novelty_attempts=6 \
    'evo_config.patch_types=[diff,full,cross]' "evo_config.patch_type_probs=$proposals" "${extra_search[@]}" \
    "evo_config.embedding_model=local/embeddinggemma@http://$OLLAMA_HOST/v1" \
    max_evaluation_jobs=4 "max_proposal_jobs=${MOTIONDISCO_PROPOSAL_JOBS:-1}" "output_dir=$result"

# Shinka can exhaust its proposal budget and return zero after CLI startup failures.
if grep -Fq "No such file or directory: 'codex'" "$result/launch_hydra.log"; then
    echo "Codex was unavailable during the search. Check $result/launch_hydra.log" >&2
    exit 127
fi
