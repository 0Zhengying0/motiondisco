# FARO GPU benchmark

Measured on 2026-12-02 on Vega node `gn22` under Slurm allocation `52329993`. Hardware was an AMD EPYC 7H12 and one NVIDIA A100-SXM4-40GB with driver 610.57.04. The build used CUDA 12.4, GCC 15.3 and the portable optimized G1 Moto kernels. OpenMP, OpenBLAS and FARO's TO worker count were set to one for every device. The allocation provided six CPU slots. Tests shared the same node, compiler flags, model cache, initial state and contact schedule. The local MotionDisco changes were tested over HEAD `02286ac` with FARO `458afa0`, acados `47b961b` and Moto `7480e6c`.

## Solver timings

Each row gives median wall time in seconds across three measured runs. One untimed warm-up preceded each configuration. Each run constructed a fresh problem. TO used two constant contact modes and 0.4 seconds per mode. KSO used the indicated number of contact modes. Both had a hard target lowering the G1 base by 2 cm in `example_scene`. KSO used its existing 0.01 feasibility threshold. TO used status, primal residual below 0.05, terminal goal satisfaction, finite robot states and a fixed initial state. The original CPU uses Python, Pinocchio, Coal and its native CPU linear solvers. `geometry` uses batched FK, collision geometry and KSO pose reconstruction with the original CPU linear solvers. `cuda` also dispatches supported FP64 dense linear solves to the GPU.

| Task | CPU solve | Geometry solve | CUDA solve | CPU / geometry | CPU build + solve | Geometry build + solve | CUDA build + solve | Feasible trials |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| KSO, 2 modes | 0.0300 | 0.0395 | 0.1776 | 0.76× | 1.1215 | 1.1647 | 1.3055 | 9/9 |
| KSO, 6 modes | 0.1132 | 0.0801 | 0.2854 | 1.41× | 1.2549 | 1.1982 | 1.3926 | 9/9 |
| TO, 5 nodes | 0.3146 | 0.2817 | 0.5209 | 1.12× | 5.5881 | 5.5768 | 5.9330 | 9/9 |
| TO, 21 nodes | 1.6891 | 1.5041 | 2.5496 | 1.12× | 7.0065 | 6.8168 | 7.9203 | 9/9 |
| TO, 41 nodes | 3.3824 | 3.0251 | 5.0165 | 1.12× | 8.7567 | 8.3619 | 10.4037 | 9/9 |
| TO, 81 nodes | 6.7778 | 6.0802 | 9.8334 | 1.11× | 12.2626 | 11.4577 | 15.2568 | 9/9 |

The build + solve measurement includes problem construction with cached generated code. Timings exclude Python startup, the one-off code generation, model generation and search orchestration. The observed speeds apply to this G1 scenario and these CPU thread settings. The measurements combine GPU parallel work with the savings from replacing Python per-pair loops. They cannot isolate the contribution of the GPU hardware alone.

## Collision update alone

Five measured repetitions followed one warm-up, with identical translated G1 trajectories. The measured interval covered setting robot and movable poses, resolving all collisions, host/device transfers and the native Coal fallback. The count columns are per update.

| Nodes | CPU (ms) | Geometry (ms) | CPU / geometry | GPU queries | Coal fallback queries |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 8.335 | 0.592 | 14.07× | 300 | 55 |
| 41 | 66.949 | 0.973 | 68.82× | 2460 | 451 |
| 401 | 664.461 | 5.146 | 129.13× | 24060 | 4411 |

The GPU regression checked all 71 G1 collision pairs over 26 nodes, including rotated objects, penetration and a non-unit intermediate quaternion. Pose matrices and SE(3) retraction were checked against Pinocchio to an absolute tolerance of 1e-12. Distance tolerance was 2e-6 m and witness position tolerance was 3e-4 m. The dimensionless normal tolerance was 3e-4.

The raw tables contain one record per measured trial. The solve records include maximum constraint violation and validity. Build and replay instructions are in the example README. [Solve trials](solves.json) · [Collision trials](collision.json) · [Usage](../../examples/loco_manipulation/README.md#faro-solver-device)

## Candidate evaluation throughput on one A100

Slurm job `52337482` completed on Vega node `gn48`. Each batch replayed the same eight G1 contact plans on one A100-SXM4-40GB using `geometry`. Each evaluator ran in a new process pinned to one physical core. Batch time includes process startup, problem construction, KSO and TO. Environment staging and the initial solver warm-up preceded timing. The benchmark rotated execution order across three repetitions. [Raw candidate records](../faro-throughput-52337482.json) · [Benchmark script](../../scripts/benchmark_faro_throughput.py)

| Concurrent candidates | Repeat 1 (s) | Repeat 2 (s) | Repeat 3 (s) | Median batch (s) | Candidates/min at median | Speedup over serial |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 277.79 | 102.91 | 102.86 | 102.91 | 4.66 | 1.00× |
| 2 | 153.38 | 60.24 | 60.26 | 60.26 | 7.96 | 1.71× |
| 4 | 154.39 | 55.84 | 39.67 | 55.84 | 8.60 | 1.84× |

First-use KSO times in the newly used worker directories reached 138–152 s in repeat 1. Four workers finished 4.42 s faster than two at the median. Two workers were marginally faster in the first repeat, and four were faster in the other two. LLM proposal generation and the search scheduler were outside the timed interval, so a full-search speedup still requires an end-to-end measurement.

All 72 evaluations passed KSO. Seven distinct plans consistently reached TO status 0. The remaining plan, `reach-box`, consistently returned status 1 and a maximum constraint violation of 9.84. It reached the hard goal and passed the evaluator's physical validity check. Each candidate's status, validity and reported maximum violation agreed across all nine batches.
