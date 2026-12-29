# Banana 全程轨迹优化重试 · 54423639_0

**4 次全程尝试均未通过验收。** Slurm 正常结束（`COMPLETED`，退出码 `0:0`），耗时 1 小时 13 分 48 秒。预设策略已用尽，未生成 `solution`。本次分配 1.23 GPU 小时，无模型调用。

| 全程尝试 | KSO 最大违反量 | TO 最佳原始残差 | TO 最终最大违反量 | 结果 |
|---|---:|---:|---:|---|
| [默认参数](banana_real/01_native/report.json) | 0.14647 | — | — | 末端右手姿态超限 |
| [低障碍参数](banana_real/02_low_mu/report.json) | 0.00521 | 1.936 | 6.799 | TO 残差最低，未收敛 |
| [修复末 2 段后](banana_real/full_from_12/report.json) | 0.07286 | — | — | 末端右手姿态超限 |
| [修复末 4 段后](banana_real/full_from_10/report.json) | 0.00921 | 3.277 | 12.745 | TO 未收敛 |

全程使用同一份 14 阶段接触计划，共 280 个区间。KSO 上限为 0.01。两次进入全程 TO 的求解均迭代 300 次，状态为 1，验收要求状态为 0 且最终最大违反量不超过 0.05。另有两次局部优化仅用于构造初值。

## 物理检查

两条最终轨迹的起点和终点检查均通过，物理检查均在最后阶段失败。[低障碍参数](banana_real/02_low_mu/to_diagnostics.json)和[修复末 4 段后](banana_real/full_from_10/to_diagnostics.json)的动力学力残差分别为体重的 6.33% 和 13.02%（上限 5%），左脚与箱顶最大间隙分别为 3.17 和 5.06 厘米（上限 2 厘米）。

`full_from_10` 的[第 47 次迭代](banana_real/full_from_10/best_run.pkl)通过了[独立物理和起终点检查](banana_real/full_from_10/best_diagnostics.json)，机器人终点位置误差 1.82 厘米。可保留作初值，仍未达到 TO 验收标准。[低障碍参数的最佳迭代](banana_real/02_low_mu/best_diagnostics.json)在第 220 个节点左踝横滚关节超限 0.0551 rad，超过 0.02 rad 的允许余量。

与[原作业第 3 轮](../run-20261222T030005Z-1f0qCn/banana_real/turns/0003/0000/report.json)相比，本次最小的全程 TO 最佳原始残差（1.936）和最终最大违反量（6.799）均高于原记录（0.541 和 3.960）。原作业迭代 900 次，预算不同。

[作业日志](slurm-54423639_0.log) · [全部尝试及资源记录](banana_real/status.json) · [输入轨迹来源](source/banana/review.json)
