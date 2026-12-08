// Run with the CUDA library preloaded. Compare the packed solver ABI to
// independent, column-major Eigen results, including offsets and aliasing.
#include <Eigen/Dense>
#include <blasfeo_d_aux.h>
#include <vector>
#include <blasfeo_d_aux_ext_dep.h>
#include <blasfeo_d_blasfeo_api.h>
#include <dlfcn.h>
#include <iostream>
#include <stdexcept>

using Eigen::MatrixXd;
using Eigen::VectorXd;

struct Matrix {
    blasfeo_dmat data;
    explicit Matrix(MatrixXd values) {
        blasfeo_allocate_dmat(values.rows(), values.cols(), &data);
        blasfeo_pack_dmat(values.rows(), values.cols(), values.data(), values.rows(), &data, 0, 0);
    }
    MatrixXd read() {
        MatrixXd values(data.m, data.n);
        blasfeo_unpack_dmat(data.m, data.n, &data, 0, 0, values.data(), data.m);
        return values;
    }
    ~Matrix() { blasfeo_free_dmat(&data); }
};

struct Vector {
    blasfeo_dvec data;
    explicit Vector(VectorXd values) {
        blasfeo_allocate_dvec(values.size(), &data);
        blasfeo_pack_dvec(values.size(), values.data(), 1, &data, 0);
    }
    VectorXd read() {
        VectorXd values(data.m);
        blasfeo_unpack_dvec(data.m, &data, 0, values.data(), 1);
        return values;
    }
    ~Vector() { blasfeo_free_dvec(&data); }
};

void verify(const MatrixXd &actual, const MatrixXd &expected) {
    if (!actual.isApprox(expected, 1.e-11))
        throw std::runtime_error("CUDA result differs from the dense reference");
}

int main() {
    auto count =
        reinterpret_cast<unsigned long long (*)()>(dlsym(RTLD_DEFAULT, "motiondisco_cuda_calls"));
    if (!count)
        throw std::runtime_error("CUDA backend is missing");
    // A tall panel with distinct A and B. Build C so that the requested
    // lower triangle of C + A B^T has a known Cholesky factor.
    const int m = 37, n = 23, k = 7;
    MatrixXd left = MatrixXd::Random(m, k), right = MatrixXd::Random(n, k);
    MatrixXd l = MatrixXd::Random(m, n).triangularView<Eigen::Lower>();
    l.diagonal().array() += 4.;
    MatrixXd panel = MatrixXd::Random(m + 3, n + 2);
    panel.block(2, 1, m, n) = l * l.topRows(n).transpose() - left * right.transpose();
    Matrix a(left), b(right), c(panel);
    blasfeo_dsyrk_dpotrf_ln_mn(m, n, k, &a.data, 0, 0, &b.data, 0, 0, &c.data, 2, 1, &c.data, 2, 1);
    panel.block(2, 1, m, n).triangularView<Eigen::Lower>() = l;
    verify(c.read(), panel);

    Matrix factor(l);
    MatrixXd extended = MatrixXd::Identity(m, m);
    extended.leftCols(n) = l;
    VectorXd v = VectorXd::Random(m);
    Vector forward(v), backward(v);
    blasfeo_dtrsv_lnn_mn(m, n, &factor.data, 0, 0, &forward.data, 0, &forward.data, 0);
    blasfeo_dtrsv_ltn_mn(m, n, &factor.data, 0, 0, &backward.data, 0, &backward.data, 0);
    verify(extended * forward.read(), v);
    verify(extended.transpose() * backward.read(), v);

    MatrixXd rhs = MatrixXd::Random(9, n);
    Matrix solution(rhs);
    blasfeo_dtrsm_rltn(9, n, 0.5, &factor.data, 0, 0, &solution.data, 0, 0, &solution.data, 0, 0);
    verify(solution.read() * l.topRows(n).transpose(), 0.5 * rhs);

    MatrixXd general = MatrixXd::Random(m, n);
    Matrix lu(general);
    std::vector<int> pivots(n);
    blasfeo_dgetrf_rp(m, n, &lu.data, 0, 0, &lu.data, 0, 0, pivots.data());
    for (int i = 0; i < n; ++i)
        general.row(i).swap(general.row(pivots[i]));
    MatrixXd packed = lu.read();
    MatrixXd lower = packed.triangularView<Eigen::StrictlyLower>();
    lower.diagonal().setOnes();
    MatrixXd upper = packed.topRows(n).triangularView<Eigen::Upper>();
    verify(lower * upper, general);
    if (count() != 5)
        throw std::runtime_error("unexpected number of CUDA calls");
    std::cout << "FP64 CUDA factorization and triangular solve checks passed\n";
}
