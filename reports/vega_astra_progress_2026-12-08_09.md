# Vega 上的 MotionDisco 复现记录 · 2026 年 12 月 8–9 日

Astra 两轮搜索都没有在 Parkour 1 找到论文口径的有效计划。用已保存的候选做对照后，已经得到一条能触及高桌、能在去掉最终位置目标时通过全部 27 个接触模式的运动学轨迹。带原始双目标的完整计划仍未通过 KSO，尚未进入 TO。以下日期采用 Europe/Brussels。

## 上周文档与复现基线

- **上周可核实的 Vega 文档（12 月 2 日）**：[FARO GPU benchmark](faro_gpu_benchmark/README.md)。绝对路径为 `/ceph/hpc/data/d2026d03-122-users/eudianyu/Zhengying/motiondisco/reports/faro_gpu_benchmark/README.md`。文档记录了 Vega 上 CPU、GPU 几何计算与 CUDA 线性求解的基准测试。
- **更早的 Qwen 九场景复现记录（11 月 24 日）**：[Karolina 复现进度](../docs/karolina_reproduction_progress.md)。仓库路径为 `docs/karolina_reproduction_progress.md`。其中的本地物理有效指标 `to_valid` 与本次论文有效率使用不同判据。

## 12 月 8 日 · 重算总体成功率，核查 Astra 生成记录

以论文表 1 的八个场景等权平均，成功要求同一候选通过运动学可行性检查（KSO）且轨迹优化（TO）收敛。分母含初始节点，第九个附加场景单列。旧轮场景 5、6 分别采用补跑作业 `52683544_5`、`52393307_6`。[逐场景统计与论文出处](astra_52683544_paper_comparison.txt)

| 提案比例（局部修改／重写／交叉） | 八场景等权有效率 | 汇总有效节点 | 至少一个有效计划的场景 |
|---|---:|---:|---:|
| Astra 50/50/0 | 22.87% | 31/174 | 6/8 |
| Astra 60/30/10 | 18.81% | 25/174 | 5/8 |
| 论文 | 63.63% | — | 8/8 |

新轮与论文相差 44.82 个百分点。两轮九场景的 372 个生成候选对应 375 次尝试，全部留有提示、回答、补丁，其中 369 次有非空公开推理摘要。Parkour 1 的 78 个生成候选中，1 个因缩进错误未生成计划，其余 77 个每次落脚都选地面。新轮 g21 的直接子节点 g27 收到了双脚离地约 0.73 m 的反馈，提出扶桌绕行，实际接触序列仍只踩地面。在 Parkour 2，两轮 5 个收敛候选全部尝试了变换脚底支撑面。这些记录促使我们把实验缩小到 Parkour 1 的 g21。[生成记录与失败分析](astra_contact_plan_audit.md) · [逐代索引](astra_contact_plan_audit.csv)

不同场景的瓶颈也有差别。新轮 Move Through Clutter 的 10 个非重复候选全部通过 KSO，只有 1 个 TO 收敛，另有 5 个达到本地物理有效判据、4 个只留临时结果。Banana 的 g25 在父计划 g19 上增加双脚支撑阶段后仍通过 KSO，但 TO 出现踝关节超限和连杆穿桌。因此，后续比较 Qwen 和 Astra 时，应分别记录接触序列、KSO 断点和 TO 终止原因。[失败案例](astra_contact_plan_audit.md)

## 12 月 8 日 · 定位放箱失败

原始 g21 有 27 个模式，编号为 0–26。模式 21 首次要求箱底接触高桌面，双手仍抓箱、双脚仍贴地。登桌变体只把模式 8–16 内的十个脚底支撑记录从地面改为矮桌。以下各作业沿用评估种子 990723726。

| 作业 | 检查 | 结果与解释 |
|---|---|---|
| [53038794](../results/diagnostics/parkour1_g21_53038794/table/summary.json) | 原始地面计划与登桌变体 | 两组完整 KSO 均失败。模式 21 的完整求解中，左右脚离地偏差从约 37/36 cm 降到 4.5/1.9 cm。前缀定位超时，只能把首个断点缩小到 14–26；原摘要的 26 是上界。[地面组](../results/diagnostics/parkour1_g21_53038794/floor/summary.json) |
| [53075193](../results/diagnostics/parkour1_prefix_53075193/mode_21/table/summary.json) | 固定检查截至 16、18、20、21 的前缀 | 两组截至 20 都能求解。追加放箱接触后，两组均四次失败，复现了历史 g21 的断点。每个前缀都去掉了最终位置目标。[地面组](../results/diagnostics/parkour1_prefix_53075193/mode_21/floor/summary.json) |
| [53090182](../results/diagnostics/parkour1_pose_53090182/table/summary.json) | 保存模式 20 姿态，并据此初始化 21 | 地面组几乎原地踏步，箱子距高桌 2.04 m。登桌组双脚登上矮桌后从起点侧下桌，箱桌间距 2.33 m。两组均未通过模式 21。[地面组](../results/diagnostics/parkour1_pose_53090182/floor/summary.json) |
| [53111509](../results/diagnostics/parkour1_descent_53111509/target_side/summary.json) | 同一登桌计划，只改初始化时选择的下桌边缘 | 高桌侧组在模式 18 双脚越过远边并落地，模式 20 箱桌间距从对照组的 2.41 m 降至 0.96 m，模式 21 首次通过。起点侧组四次失败。[起点侧对照](../results/diagnostics/parkour1_descent_53111509/start_side/summary.json) |
| [53134145](../results/diagnostics/parkour1_placement_53134145/target_side/summary.json) | 保存高桌侧模式 21 的解，再接原任务的完整硬终态 | 模式 21 再次通过，箱底与桌面高差约 0.017 mm。完整计划的硬终态 KSO 三次失败，最好一次最大残差 0.0183，容差 0.01；TO 未运行。[模式 21 轨迹](../results/diagnostics/parkour1_placement_53134145/target_side/mode21_trajectory.pkl) |

g21 的 `walk()` 确定左右脚如何交替接触，但不指定朝高桌前进的位移。原前缀求解又会去掉最终位置目标，默认初始化用起点方向选择下桌边缘。两项因素分别有生成代码、保存的姿态和同计划对照支持。高桌侧变体含人工修改，故这些诊断不回填 Astra 自主搜索的成功率。[步态辅助函数](../examples/loco_manipulation/env.py#L159) · [初始化改动](../scripts/parkour1_descent.patch)

## 12 月 9 日 · 分离最终位置目标

作业 **53143957** 从同一条模式 21 轨迹初始化，保留全部 27 个接触模式，移除骨盆和白箱的最终位置目标后，完整 KSO 通过。因此跳过了原定在失败时才做的模式 24、25 前缀检查。模式 21–26 中箱子中心和骨盆的位置均保持不变；这条解满足了接触安排，但没有把两者送到指定坐标。[求解结果](../results/diagnostics/parkour1_no_goal_53143957/target_side/summary.json) · [完整轨迹](../results/diagnostics/parkour1_no_goal_53143957/target_side/mode26_trajectory.pkl)

| 对象 | 完整无目标解的终态 xyz（m） | 原任务目标 xyz（m） | 三维距离 |
|---|---|---|---:|
| 骨盆 | (0.823, 0.146, 0.777) | (0.700, 0, 0.788) | 19.1 cm |
| 白箱中心 | (1.039, 0.263, 1.265) | (1.100, 0, 1.265) | 27.0 cm |

箱子已达到桌面高度，位置误差以 y 方向的 26.3 cm 为主。无终态目标的 KSO 不构建额外的目标终点状态；与带硬目标的运行相比，不能仅凭这两次结果判断是骨盆还是箱子的目标造成困难。[原任务目标](../submodules/faro/src/scenes/motiondisco/parkour_pick_place_1/goals.py) · [KSO 终点状态定义](../submodules/faro/src/faro/tasks/kso_task.py#L47)

### 53146966 · 骨盆目标可达，白箱位置目标单独求解仍失败

作业在 gn04 正常结束，退出码 0:0，耗时 8 分 44 秒。两组都使用 53143957 保存的完整轨迹、相同的 27 个接触模式、评估种子 990723726 和硬目标终点。每组最多做三次 KSO 求解。[实验脚本](../scripts/parkour1_g21_single_goal.py) · [作业日志](../logs/md-p1-single-goal-53146966.out)

| 唯一的终态硬目标 | 完整 KSO | 观察 |
|---|---|---|
| 白箱中心 (1.100, 0, 1.265) m | 三次均未通过 | 三次中最小的最大约束残差为 0.01969，接受阈值为 0.01。重复出现的残差集中于模式 20 的右手贴箱朝向、躯干与白箱碰撞。未保存可行终态，不能从这个数反推箱子偏离目标几厘米。[箱子组摘要](../results/diagnostics/parkour1_single_goal_53146966/box_only/summary.json) |
| 骨盆 (0.700, 0, 0.788) m | 通过 | 骨盆距目标 1.61 mm。未受终态约束的箱子中心最终在 (1.0424, 0.2581, 1.2650) m，距原目标 26.45 cm，其中 y 偏差为 25.81 cm。首次触桌时箱子 y 已为 0.2599 m。[骨盆组摘要](../results/diagnostics/parkour1_single_goal_53146966/pelvis_only/summary.json) · [轨迹](../results/diagnostics/parkour1_single_goal_53146966/pelvis_only/trajectory.pkl) |

从相同初值出发，只保留白箱位置目标就能复现失败。现有证据指向首次放箱时的横向位置和持箱姿态，尚不能判定该目标几何不可达。可从已知可行落点开始，沿桌面逐步移向原白箱目标，每步用上一条可行解初始化，比较可达位置及首次反复出现的约束偏差。本次诊断只运行 KSO；恢复原始双目标并通过完整 KSO、TO 后再计入论文口径的有效计划。

### 12 月 9 日 · 教授演示与跨场景归因

重新按论文判据核对 Qwen 5456437 和两轮 Astra。Qwen 为 5.08%（5/174）；Astra 为 22.87% 和 18.81%。固定最新一轮的候选和 KSO 结果，理想 TO 的八场景等权上限为 36.17%。对最新轮 25 条收敛轨迹重新运行物理检查，其中 22 条通过。演示收录搬箱登桌 g3、穿越障碍 g9，以及最终位置仍有 15.65 cm 偏差的 Parkour 2 g22。[离线演示](professor_demo_2026-12-09/demo.html) · [逐场景及逐轨迹数据](professor_demo_2026-12-09/evidence.json) · [中文讲稿和复查口径](professor_demo_2026-12-09/汇报提纲.md)

提交两个原判据对照。53183594 比较 Parkour 1 的直接和分步箱子目标，每组最多八次 KSO；53183917 比较 Clutter 五条归档轨迹的冷启动与续算，每组每条最多 100 次 TO 外层迭代。汇报中的总体成功率取已归档的自主搜索，两个新作业另行统计。

### 12 月 9 日 · Astra 八场景提率实验

当前研究目标为先将 Astra 的八场景等权严格有效率提升到论文的 63.63%。评估使用同一代的 `public.ik_feasible == true` 且 `public.to_converged == true`，共 174 个预算节点（含各场景的种子）。八场景覆盖率、KSO 通过率和单个可行前缀是辅助指标。[论文表 1](https://arxiv.org/html/2606.06139#S4.T1)

**哪些场景决定总体差距。** 60/30/10 基线与论文相差 44.82 个百分点。Banana、Clutter、Box Stacking、Parkour 2 的逐场差距分别为 70.30、66.66、63.63、61.76 个百分点。除以 8 后，这四场合计贡献 32.79 个百分点，约占总体差距 73%。即使把 Parkour 1 从零提升到论文的 38.88%，也只能带动整体增加 4.86 个百分点。[原始分场数据](astra_52683544_paper_comparison.txt)

**进度反馈与父节点排序。** 最新一轮的 101 个 KSO 失败节点均为零分。重新查阅 `extra.json`，其中 63 个至少有一个已通过的非普通步行接触事件，另有 7 个接触可行但终点未达到。Box Stacking 的 g9 有 11/12 个接触事件在已验证的可行前缀中，得分仍和空种子相同。按真实父子关系回查，最新一轮从严格成功父节点产生的 20 个子节点有 7 个严格成功，从未通过 KSO 的父节点产生的 62 个子节点有 2 个严格成功。两组覆盖的场景和搜索阶段不同，这个对比只能支持测试父节点排序。[逐代父节点与反馈](astra_contact_plan_audit.csv)

**论文提示与本地提示的动作范围不同。** 附录 A.1 的提示只让模型生成类型 1 的接触；本地基线还向 Astra 提供了类型 2 的滑动接触。按输出序列中是否实际出现类型 2 逐代核查两轮记录，计入所有生成候选（包含生成后被判重复的候选），不含初始节点。[论文附录 A.1](https://arxiv.org/html/2606.06139#A1.SS1)

| 场景 | 生成计划含类型 2 · 严格成功/候选 | 仅类型 1 · 严格成功/候选 |
|---|---:|---:|
| Move Through Clutter | 0/22 | 4/6 |
| Parkour 2 | 0/38 | 5/28 |
| Under-Table Pick & Place | 13/25 | 1/1 |

Clutter 的滑动组有 15 个候选实际通过了 KSO，全部未达到 TO 收敛。Parkour 2 的滑动组只有 1 个通过 KSO。足底支撑面、接触顺序和继承的父节点也可能与滑动同时变化。Under-Table 已有 13 条含滑动的严格成功计划，因此跨场景效果需要分别验证。

| 作业 | 预先规定的改动 | 参考与判定 |
|---|---|---|
| 53183978 · 全八场景 | Astra 自主生成，保留 60/30/10、四岛、模型、种子 42 与原始目标。父节点按 KSO 前缀进度、完整 KSO、TO 严格收敛分层；提示要求核查脚底支撑与放箱位置。两个 Parkour 的无终态前缀可利用原始目标方向初始化下桌边，前缀约束和终态容差保持原设定。 | 与 52686782 比较各场和八场等权率，同时报告缺失、临时结果和分场代号。组合实验只估计整套改动的表现。CPU 作业 53183989 在数组结束后一次性写入 `results/md_astra_experiments/strict_progress/53183978_summary.json`。 |
| 53183996 · 两场提示对照 | Clutter 15 节点、Parkour 2 共 34 节点。沿用历史 60/30/10、legacy 评分、原求解器和种子。系统提示增加一条只用类型 1 的指令，求解器接受范围维持基线。不删除违规候选，不补发名额。 | 与同场的 52686782_5 和 _7 分别比较；先核查含滑动的代数，再看 KSO 与严格有效分子。CPU 作业 53184013 写入 `results/md_astra_experiments/sticking_prompt/53183996_summary.json`。 |

汇总程序已在旧数组上复核出 25/174、八场景 18.81% 和 8 个仅有临时结果的节点。两个新数组的结果各自统计，单计划人工修复不回填。分数分层、下桌初值和反馈相关路径通过 21 个测试。[汇总程序](../scripts/summarize_astra_benchmark.py)
