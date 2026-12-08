#!/bin/bash
#SBATCH --job-name=md-codex-probe
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:05:00
#SBATCH --mail-user=zy.xu@tum.de
#SBATCH --mail-type=END,FAIL
#SBATCH --output=logs/md-codex-probe-%j.out

# Submit from the MotionDisco repository root. This tests the compute-node
# route to Codex from the same partition used by the full FARO search.
set -euo pipefail
repo=$(cd "${SLURM_SUBMIT_DIR:?}" && pwd -P)
runtime=${FARO_VEGA_RUNTIME:-"$repo/../vega-faro-runtime"}
unset OPENAI_API_KEY CODEX_API_KEY OPENAI_BASE_URL
scratch=$(mktemp -d "${WORKDIR:-${TMPDIR:-/tmp}}/md-codex.XXXXXX")
source "$repo/scripts/vega_codex_env.sh" "$runtime" "$scratch"
cd "$scratch"
echo "Codex executable: $(command -v codex)"
codex --version
codex login status
printf '%s\n' 'Reply with exactly ASTRA_OK.' | codex exec --ephemeral \
    --ignore-user-config --skip-git-repo-check --sandbox read-only \
    --model gpt-6.2-astra -c 'forced_login_method="chatgpt"' \
    -c 'model_reasoning_effort="high"' -c 'web_search="disabled"' \
    --disable shell_tool --disable apps --output-last-message "$scratch/answer" -
[[ "$(<"$scratch/answer")" == ASTRA_OK ]]
echo "ASTRA_OK on $(hostname)"
