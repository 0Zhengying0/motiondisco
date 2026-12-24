#!/bin/bash
# Freeze the deterministic Banana retry independently of the original Astra campaign.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
review=${1:-results/diagnostics/banana_to_review_54356571_0}
run=$(bash scripts/astra_faro/snapshot.sh banana-to)
src="$run/source"
mkdir "$src/banana"
cp "$review"/{project.py,review.json,warm_start.pkl,request.json} "$src/banana/"
cp scripts/rebalance_route_forces.py "$src/banana/"
(cd "$src" && sha256sum banana/* >> sha256.txt)
echo "$run"
