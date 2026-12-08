# Sourced by the Vega submitter and jobs. An optional second argument stages
# the whole CLI package next to the executable on the node-local filesystem.
codex_package="${1:?expected Vega runtime directory}/codex-0.173.0-alpha.4.1"
if [[ ! -x "$codex_package/codex" ]]; then
    echo "Missing pinned Vega Codex executable: $codex_package/codex" >&2
    return 127
fi
if [[ -n ${2:-} ]]; then
    cp -a "$codex_package" "$2/codex-cli"
    codex_package="$2/codex-cli"
fi
export PATH="$codex_package:$PATH"
hash -r
