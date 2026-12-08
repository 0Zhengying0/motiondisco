#!/usr/bin/env bash
# Build against the SAME shared, panel-major BLASFEO used by FARO.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
prefix=${1:?expected ENV_PREFIX and optional BLASFEO_PREFIX}
blasfeo=${2:-$prefix}
nvcc=${NVCC:-nvcc}
arch=${CUDA_ARCH:-80}
output="$prefix/lib/libmotiondisco_cuda.so"
mkdir -p "$prefix/lib"
temp=$(mktemp "$output.XXXXXX")
trap 'rm -f "$temp"' EXIT
"$nvcc" -std=c++17 -O3 -shared -Xcompiler=-fPIC --cudart=static \
    --default-stream per-thread -gencode "arch=compute_${arch},code=[sm_${arch},compute_${arch}]" \
    -Xlinker=-rpath -Xlinker='$ORIGIN' -I"$blasfeo/include" -L"$blasfeo/lib" \
    "$root/native/faro_cuda/blasfeo_cuda.cu" -lblasfeo -o "$temp"
chmod 755 "$temp"
mv -f "$temp" "$output"
"$root/scripts/build_faro_geometry.sh" "$prefix"
