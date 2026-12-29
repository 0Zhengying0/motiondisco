#!/bin/bash
# Freeze only the same scene's prior Astra attempts and the follow-up TO diagnostics.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
prior=${1:-results/astra_faro/run-20261222T030005Z-1f0qCn/banana_real}
retry=${2:-results/astra_faro/banana-to-20261223T012019Z-GN6d7o/banana_real}
run=$(bash scripts/astra_faro/snapshot.sh banana-search)
python3 scripts/astra_faro/banana_search.py "$prior" "$retry" "$run/source/banana_history.json"
(cd "$run/source" && sha256sum banana_history.json >> sha256.txt)
echo "$run"
