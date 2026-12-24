#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
run=$(bash scripts/astra_faro/snapshot.sh)
echo "Run $run"
sbatch --test-only --output="$run/slurm-%A_%a.log" "$run/source/worker.sbatch" "$run"
array=$(sbatch --parsable --output="$run/slurm-%A_%a.log" "$run/source/worker.sbatch" "$run")
array=${array%%;*}
echo "$array" > "$run/array.id"
echo "Array $array"
summary=$(sbatch --parsable --partition=cpu --nodes=1 --ntasks=1 --cpus-per-task=1 --mem=2G --time=00:08:00 \
    --mail-type=NONE --job-name=astra-faro-summary --dependency="afterany:$array" \
    --output="$run/summary-%j.log" --wrap="python3 '$run/source/summary.py' '$run' '$array'")
echo "${summary%%;*}" > "$run/summary.id"
echo "Summary ${summary%%;*}"
