#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
mkdir -p results/astra_faro
run=$(mktemp -d "$PWD/results/astra_faro/${1:-run}-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
mkdir "$run/source"
cp scripts/astra_faro/{worker.sbatch,summary.py} scripts/qwen_campaign.tsv scripts/karolina_performance.py "$run/source/"
tar --exclude=__pycache__ --exclude='*.pyc' --exclude='moto_gen' --exclude='solvers/c_generated_code' \
    --exclude='initial_parkour_push.py' --exclude='examples/loco_manipulation/initial.py' \
    -czf "$run/source/source.tar.gz" examples/loco_manipulation shinka submodules/faro/src \
    scripts/astra_faro scripts/vega_codex_env.sh scripts/verify_route_trajectory.py scripts/with_faro_solver.sh
git rev-parse HEAD > "$run/source/motiondisco.commit"
git -C submodules/faro rev-parse HEAD > "$run/source/faro.commit"
git status --short > "$run/source/changes.txt"
(cd "$run/source" && sha256sum source.tar.gz worker.sbatch summary.py qwen_campaign.tsv karolina_performance.py > sha256.txt)
echo "$run"
