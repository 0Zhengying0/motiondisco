#!/usr/bin/env bash
# Publish the selected solver to the evaluator and any child interpreters.
set -euo pipefail
prefix=${1:?expected FARO environment prefix}
shift
export MOTIONDISCO_SOLVER_DEVICE=${MOTIONDISCO_SOLVER_DEVICE:-geometry}
# Remove only this backend when a caller selects CPU linear solves inside
# an environment that already preloads the CUDA BLASFEO implementation.
if [[ "$MOTIONDISCO_SOLVER_DEVICE" != cuda && "${LD_PRELOAD:-}" == *libmotiondisco_cuda.so* ]]; then
    read -r -a libraries <<< "${LD_PRELOAD//:/ }"
    keep=()
    for library in "${libraries[@]}"; do
        if [[ "${library##*/}" != libmotiondisco_cuda.so ]]; then keep+=("$library"); fi
    done
    export LD_PRELOAD="${keep[*]}"
fi
case "$MOTIONDISCO_SOLVER_DEVICE" in
    cpu) exec "$@" ;;
    cuda)
        library="$prefix/lib/libmotiondisco_cuda.so"
        if [[ ! -r "$library" ]]; then
            echo "Missing $library. Run scripts/build_faro_cuda.sh for this environment." >&2
            exit 1
        fi
        export LD_PRELOAD="$library${LD_PRELOAD:+:$LD_PRELOAD}"
        ;;
    geometry) ;;
    *) echo "MOTIONDISCO_SOLVER_DEVICE must be cpu, geometry or cuda" >&2; exit 2 ;;
esac
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:+$LD_LIBRARY_PATH:}$prefix/lib"
# A failed preload may be ignored by the ELF loader. Probe before the search.
"$prefix/bin/python" -c 'import ctypes, os, sys
geometry = ctypes.CDLL(sys.prefix + "/lib/libmotiondisco_geometry.so")
if not geometry.md_geometry_probe():
    sys.exit("FARO requires a visible CUDA device")
if os.environ["MOTIONDISCO_SOLVER_DEVICE"] == "cuda" and not ctypes.CDLL(None).motiondisco_cuda_probe():
    sys.exit("FARO CUDA linear solver probe failed")'
exec "$@"
