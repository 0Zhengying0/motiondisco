#!/bin/bash
# Freeze the current search code once on the login node for the whole array.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd -P)
cd "$repo"
runtime=${FARO_VEGA_RUNTIME:-"$repo/../vega-faro-runtime"}
source "$repo/scripts/vega_codex_env.sh" "$runtime"
"$codex_package/codex" --version >&2
output="$repo/results/md_astra_campaign"
mkdir -p "$output" "$repo/logs"
snapshot=$(mktemp -d "$output/source.XXXXXXXX")
tar --exclude=__pycache__ --exclude='*.pyc' --exclude='moto_gen' --exclude='solvers/c_generated_code' \
    -czf "$snapshot/source.tar.gz" examples/loco_manipulation shinka submodules/faro/src \
    scripts/qwen_campaign.tsv scripts/vega_codex_env.sh scripts/with_faro_solver.sh scripts/karolina_performance.py scripts/vega_astra_campaign.sbatch
git rev-parse HEAD > "$snapshot/motiondisco.commit"
git -C submodules/faro rev-parse HEAD > "$snapshot/faro.commit"
(cd "$snapshot" && sha256sum source.tar.gz > sha256.txt)
sbatch --parsable "$@" scripts/vega_astra_campaign.sbatch "$snapshot"
