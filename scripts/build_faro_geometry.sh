#!/usr/bin/env bash
# Build the batched FK / collision backend against the FARO environment's Coal.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
prefix=${1:?expected FARO environment prefix}
arch=${CUDA_ARCH:-80}
cxx=${CXX:-c++}
if [[ -z "${CXX:-}" && -x "$prefix/bin/x86_64-conda-linux-gnu-c++" ]]; then
    cxx="$prefix/bin/x86_64-conda-linux-gnu-c++"
fi
mkdir -p "$prefix/lib"
temp=$(mktemp -d "$prefix/lib/.faro-geometry.XXXXXX")
trap 'rm -rf "$temp"' EXIT
"$cxx" -std=c++17 -O3 -fPIC -I"$prefix/include" -I"$prefix/include/eigen3" \
    -c "$root/native/faro_cuda/coal_batch.cpp" -o "$temp/coal.o"
"${NVCC:-nvcc}" -std=c++17 -O3 --shared -Xcompiler=-fPIC --cudart=static \
    --default-stream per-thread -gencode "arch=compute_${arch},code=[sm_${arch},compute_${arch}]" \
    -Xlinker=-rpath -Xlinker='$ORIGIN' "$root/native/faro_cuda/geometry.cu" \
    "$temp/coal.o" -L"$prefix/lib" -lcoal -o "$temp/libmotiondisco_geometry.so"
mv -f "$temp/libmotiondisco_geometry.so" "$prefix/lib/libmotiondisco_geometry.so"
