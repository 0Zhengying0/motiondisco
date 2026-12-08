// FP64 stage solves for the shared BLASFEO ABI used by HPIPM and Moto.
// Pack through BLASFEO's public API so panel sizes need not be hard-coded.
#include <blasfeo_d_aux.h>
#include <blasfeo_d_blasfeo_api.h>
#include <cuda_runtime.h>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {
std::atomic<unsigned long long> calls{0};

void check(cudaError_t status) {
    if (status != cudaSuccess) {
        // BLASFEO's C API has no error return. Never return an unsolved block.
        std::fprintf(stderr, "FARO CUDA linear solve failed: %s\n", cudaGetErrorString(status));
        std::abort();
    }
}

struct Workspace {
    std::vector<double> host;
    double *device = nullptr;
    size_t capacity = 0;

    void resize(size_t elements) {
        host.resize(elements);
        if (elements > capacity) {
            check(cudaFree(device));
            check(cudaMalloc(&device, elements * sizeof(double)));
            capacity = elements;
        }
    }
    void upload() {
        check(
            cudaMemcpy(device, host.data(), host.size() * sizeof(double), cudaMemcpyHostToDevice));
    }
    void download(size_t count) {
        check(cudaGetLastError());
        check(cudaMemcpy(host.data(), device, count * sizeof(double), cudaMemcpyDeviceToHost));
        ++calls;
    }
    ~Workspace() { cudaFree(device); }
};
thread_local Workspace work;

// Each stage factor is small. One block owns the factor, allowing all pivot
// updates to share a barrier without one host launch per column.
__global__ void cholesky(double *c, int m, int n, int k, const double *a, const double *b) {
    for (int j = 0; j < n; ++j) {
        for (int i = j + threadIdx.x; i < m; i += blockDim.x) {
            double v = c[i + m * j];
            for (int p = 0; p < k; ++p)
                v += a[i + m * p] * b[j + n * p];
            for (int p = 0; p < j; ++p)
                v -= c[i + m * p] * c[j + m * p];
            c[i + m * j] = v;
        }
        __syncthreads();
        __shared__ double inv;
        if (threadIdx.x == 0) {
            const double pivot = c[j + m * j];
            inv = pivot > 0.0 ? 1.0 / sqrt(pivot) : 0.0;
        }
        __syncthreads();
        for (int i = j + threadIdx.x; i < m; i += blockDim.x)
            c[i + m * j] *= inv;
        __syncthreads();
    }
}

__global__ void lu(double *a, int m, int n, double *pivots) {
    __shared__ int pivot;
    for (int j = 0; j < min(m, n); ++j) {
        if (threadIdx.x == 0) {
            pivot = j;
            for (int i = j + 1; i < m; ++i)
                if (fabs(a[i + j * m]) > fabs(a[pivot + j * m]))
                    pivot = i;
            pivots[j] = pivot; // BLASFEO uses zero-based row interchanges.
        }
        __syncthreads();
        if (pivot != j) {
            for (int col = threadIdx.x; col < n; col += blockDim.x) {
                double tmp = a[j + m * col];
                a[j + m * col] = a[pivot + m * col];
                a[pivot + m * col] = tmp;
            }
        }
        __syncthreads();
        double diag = a[j + m * j];
        if (diag != 0.) {
            for (int i = j + 1 + threadIdx.x; i < m; i += blockDim.x)
                a[i + m * j] /= diag;
        }
        __syncthreads();
        for (int col = j + 1; col < n; ++col)
            for (int i = j + 1 + threadIdx.x; i < m; i += blockDim.x)
                a[i + m * col] -= a[i + m * j] * a[j + m * col];
        __syncthreads();
    }
}

using Mat = blasfeo_dmat;
using Vec = blasfeo_dvec;
size_t extent(int m, int n) { return static_cast<size_t>(m) * n; }

void factor(int m, int n, int k, Mat *a, int ai, int aj, Mat *b, int bi, int bj, Mat *c, int ci,
            int cj, Mat *d, int di, int dj) {
    n = std::min(n, m);
    if (n <= 0)
        return;
    size_t size = extent(m, n), offset_b = size + extent(m, k);
    work.resize(offset_b + extent(n, k));
    double *h = work.host.data();
    blasfeo_unpack_dmat(m, n, c, ci, cj, h, m);
    if (k > 0) {
        blasfeo_unpack_dmat(m, k, a, ai, aj, h + size, m);
        blasfeo_unpack_dmat(n, k, b, bi, bj, h + offset_b, n);
    }
    work.upload();
    cholesky<<<1, 128>>>(work.device, m, n, k, work.device + size, work.device + offset_b);
    work.download(size);
    // Only the lower trapezoid belongs to the output, including for aliases.
    for (int j = 0; j < n; ++j)
        blasfeo_pack_dmat(m - j, 1, h + j + m * j, m, d, di + j, dj + j);
    d->use_dA = di == 0 && dj == 0;
    for (int j = 0; j < n; ++j)
        d->dA[j] = h[j + m * j] > 0 ? 1. / h[j + m * j] : 0.;
}

// One RHS per block. The transposed view also covers right-side solves.
// A rectangular lower factor represents [L 0; B I] (the HPIPM affine row).
__global__ void triangular(double *rhs, const double *a, const double *inv, int rows, int order,
                           int pivots, bool right, bool lower, bool transpose, double alpha) {
    int vec = blockIdx.x;
    double *x = rhs + (right ? vec : vec * rows);
    int inc = right ? rows : 1;
    bool reverse = lower == (transpose != right);
    for (int i = threadIdx.x; i < order; i += blockDim.x)
        x[i * inc] *= alpha;
    __syncthreads();
    for (int t = 0; t < order; ++t) {
        int j = reverse ? order - 1 - t : t;
        if (j < pivots && threadIdx.x == 0)
            x[j * inc] *= inv[j];
        __syncthreads();
        double value = x[j * inc];
        int begin = reverse ? 0 : j + 1;
        int end = reverse ? j : order;
        for (int i = begin + threadIdx.x; i < end; i += blockDim.x) {
            int row = (transpose != right) ? j : i;
            int col = (transpose != right) ? i : j;
            if (col < pivots)
                x[i * inc] -= a[row + col * order] * value;
        }
        __syncthreads();
    }
}

void backsolve(int m, int n, int pivots, bool right, bool lower, bool transpose, bool unit,
               double alpha, Mat *a, int ai, int aj, Mat *b, int bi, int bj, Mat *d, int di, int dj,
               Vec *x = nullptr, int xi = 0, Vec *z = nullptr, int zi = 0) {
    if (m <= 0 || n <= 0)
        return;
    int order = right ? n : m;
    size_t size = extent(m, n), inv_offset = size + extent(order, pivots);
    work.resize(inv_offset + pivots);
    double *h = work.host.data();
    if (x)
        blasfeo_unpack_dvec(m, x, xi, h, 1);
    else
        blasfeo_unpack_dmat(m, n, b, bi, bj, h, m);
    if (pivots)
        blasfeo_unpack_dmat(order, pivots, a, ai, aj, h + size, order);
    for (int j = 0; j < pivots; ++j) {
        h[inv_offset + j] =
            unit ? 1.0
                 : (ai == 0 && aj == 0 && a->use_dA == 1 ? a->dA[j] : 1. / h[size + j + j * order]);
    }
    work.upload();
    triangular<<<right ? m : n, 128>>>(work.device, work.device + size, work.device + inv_offset, m,
                                       order, pivots, right, lower, transpose, alpha);
    work.download(size);
    if (z)
        blasfeo_pack_dvec(m, h, 1, z, zi);
    else
        blasfeo_pack_dmat(m, n, h, m, d, di, dj);
}
__global__ void probe_device() {}
} // namespace

extern "C" unsigned long long motiondisco_cuda_calls() { return calls.load(); }
extern "C" int motiondisco_cuda_probe() {
    probe_device<<<1, 1>>>();
    cudaError_t status = cudaGetLastError();
    if (status == cudaSuccess)
        status = cudaDeviceSynchronize();
    if (status != cudaSuccess)
        std::fprintf(stderr, "FARO CUDA probe: %s\n", cudaGetErrorString(status));
    return status == cudaSuccess;
}

extern "C" void blasfeo_dpotrf_l_mn(int m, int n, Mat *c, int ci, int cj, Mat *d, int di, int dj) {
    factor(m, n, 0, nullptr, 0, 0, nullptr, 0, 0, c, ci, cj, d, di, dj);
}
extern "C" void blasfeo_dpotrf_l(int m, Mat *c, int ci, int cj, Mat *d, int di, int dj) {
    blasfeo_dpotrf_l_mn(m, m, c, ci, cj, d, di, dj);
}

#define FUSED_ARGS                                                                                 \
    Mat *a, int ai, int aj, Mat *b, int bi, int bj, Mat *c, int ci, int cj, Mat *d, int di, int dj
extern "C" void blasfeo_dsyrk_dpotrf_ln(int m, int k, FUSED_ARGS) {
    factor(m, m, k, a, ai, aj, b, bi, bj, c, ci, cj, d, di, dj);
}
extern "C" void blasfeo_dsyrk_dpotrf_ln_mn(int m, int n, int k, FUSED_ARGS) {
    factor(m, n, k, a, ai, aj, b, bi, bj, c, ci, cj, d, di, dj);
}
extern "C" void blasfeo_dgetrf_rp(int m, int n, Mat *c, int ci, int cj, Mat *d, int di, int dj,
                                  int *ipiv) {
    int count = std::min(m, n);
    if (count <= 0)
        return;
    size_t size = extent(m, n);
    work.resize(size + count);
    double *h = work.host.data();
    blasfeo_unpack_dmat(m, n, c, ci, cj, h, m);
    work.upload();
    lu<<<1, 128>>>(work.device, m, n, work.device + size);
    work.download(size + count);
    blasfeo_pack_dmat(m, n, h, m, d, di, dj);
    d->use_dA = di == 0 && dj == 0;
    for (int j = 0; j < count; ++j) {
        ipiv[j] = static_cast<int>(h[size + j]);
        d->dA[j] = h[j + m * j] != 0. ? 1. / h[j + m * j] : 0.;
    }
}

// Decode the BLASFEO symbol suffix at compile time. HPIPM and Moto use
// these particular lower/upper, transpose and unit-diagonal variants.
#define TRSM(suffix, right, lower, trans, unit)                                                    \
    extern "C" void blasfeo_dtrsm_##suffix(int m, int n, double alpha, Mat *a, int ai, int aj,     \
                                           Mat *b, int bi, int bj, Mat *d, int di, int dj) {       \
        backsolve(m, n, right ? n : m, right, lower, trans, unit, alpha, a, ai, aj, b, bi, bj, d,  \
                  di, dj);                                                                         \
    }
TRSM(llnn, false, true, false, false)
TRSM(llnu, false, true, false, true)
TRSM(lunn, false, false, false, false)
TRSM(lunu, false, false, false, true)
TRSM(rlnn, true, true, false, false)
TRSM(rltn, true, true, true, false)

#define VEC_ARGS Mat *a, int ai, int aj, Vec *x, int xi, Vec *z, int zi
#define TRSV(suffix, lower, trans, unit)                                                           \
    extern "C" void blasfeo_dtrsv_##suffix(int m, VEC_ARGS) {                                      \
        backsolve(m, 1, m, false, lower, trans, unit, 1., a, ai, aj, nullptr, 0, 0, nullptr, 0, 0, \
                  x, xi, z, zi);                                                                   \
    }
TRSV(lnn, true, false, false)
TRSV(lnu, true, false, true)
TRSV(ltn, true, true, false)
TRSV(ltu, true, true, true)
TRSV(unn, false, false, false)
TRSV(utn, false, true, false)
extern "C" void blasfeo_dtrsv_lnn_mn(int m, int n, VEC_ARGS) {
    if (n <= 0)
        return;
    backsolve(std::max(m, n), 1, n, false, true, false, false, 1., a, ai, aj, nullptr, 0, 0,
              nullptr, 0, 0, x, xi, z, zi);
}
extern "C" void blasfeo_dtrsv_ltn_mn(int m, int n, VEC_ARGS) {
    backsolve(m, 1, std::min(m, n), false, true, true, false, 1., a, ai, aj, nullptr, 0, 0, nullptr,
              0, 0, x, xi, z, zi);
}
