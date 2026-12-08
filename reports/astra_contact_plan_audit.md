# Astra 接触计划生成记录与失败分析

分析范围是两轮比较所用的 18 个作业目录，包含旧配置下场景 5、6 的有效补跑。两轮各九场景、195 个节点，其中每轮 9 个是初始种子。下文的“候选”只数 Astra 生成的新节点。[逐代数据与原始目录索引](astra_contact_plan_audit.csv) · [含种子的论文口径统计](astra_52683544_paper_comparison.txt)

## 留存情况

| 配置 | 生成候选 | 生成尝试 | 保存提示、回答、补丁 | 有非空公开摘要的尝试 | 至少一次有摘要的候选 |
|---|---:|---:|---:|---:|---:|
| 50/50/0 | 186 | 187 | 187 | 183 | 183 |
| 60/30/10 | 186 | 188 | 188 | 186 | 185 |

按各代的 attempts/novelty_*/resample_*/patch_* 目录计数，重试单列。375 次都有 codex_reasoning_summary.json，其中 6 次无非空摘要。接入程序请求 detailed，但只从 CLI 事件提取公开摘要，部分只有几个短标题。可审计的原始证据是当次 headless_prompt.md、llm_response.txt 里的修改说明及代码、实际评估的接触序列，以及求解器返回的反馈。程序库的 parent_id 用于核对真正的父节点。CSV 中 run_dir 相对于仓库根目录；空的布尔指标表示未记录。[摘要提取代码](../shinka/llm/providers/headless.py#L230)

## 八个论文场景的失败分布

| 配置 | 生成候选 | 代码错误 | 重复计划 | KSO 未通过 | KSO 通过、TO 仅有临时结果 | KSO 通过、TO 最终未收敛 | KSO 通过且 TO 收敛 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50/50/0 | 166 | 1 | 20 | 94 | 6 | 14 | 31 |
| 60/30/10 | 166 | 0 | 17 | 101 | 8 | 15 | 25 |

KSO 为运动学可行性检查，TO 为轨迹优化。新配置中 101 个 KSO 未通过的候选在离散终态上全部匹配。求解器对其中 65 个定位到前缀断点，7 个记录为运动学目标未达到，29 个没有确定断点。新一轮香蕉 g9 用磁盘上的评估结果统计，搜索数据库没有收录该节点。两轮各八个种子计入原来的论文比较分母，额外的跨桌搬箱场景只计入上面的记录覆盖率。

## Parkour 1 的脚底支撑面

- 两轮各有 39 个生成候选。旧轮 g5 有 Python 缩进错误。其余 77 个在实际评估序列中，每次任一只脚落脚都选择地面。两个配置在本场景都没有通过 KSO 的候选。论文附录 B.1 对本场景的描述明确包含登桌。实际提示给出箱子终态和两张桌子的几何，但任务指令只要求把箱子放到高桌。辅助函数 walk 延续双脚原有支撑面，步数也不指定水平路径。[论文任务描述](https://arxiv.org/html/2606.06139#A2.SS1) · [实际提示](../results/md_astra_campaign/parkour_pick_place_1/job_52686782_6_codex_astra/gen_27/attempts/novelty_1/resample_1/patch_1/headless_prompt.md#L153) · [walk 定义](../examples/loco_manipulation/env.py#L159)
- 在新轮的 g21，前 21 个模式可以单独求解。追加向高桌放箱的模式 21 后，四次求解都出现同样的偏差，两只脚离指定地面分别为 0.73 m、0.72 m，箱子超出台面边缘 0.18 m。g27 是 g21 的直接子节点，输入提示中包含这段反馈。Astra 的回答指出偏差接近矮桌高度，改成暂放箱子、右手接触桌侧来引导绕行。评估序列从 27 个模式增至 45 个，双脚仍只落地。整条轨迹的三次 KSO 都失败，预定扶高桌后侧的右手离该面 1.54 m。该代的前缀诊断已用尽预算，首个断点未知。新轮 36 个 KSO 未通过项中，有 25 个遇到这种没有定位断点的情况。[g21 指标](../results/md_astra_campaign/parkour_pick_place_1/job_52686782_6_codex_astra/gen_21/results/metrics.json) · [g27 修改说明](../results/md_astra_campaign/parkour_pick_place_1/job_52686782_6_codex_astra/gen_27/attempts/novelty_1/resample_1/patch_1/llm_response.txt) · [g27 指标](../results/md_astra_campaign/parkour_pick_place_1/job_52686782_6_codex_astra/gen_27/results/metrics.json)
- Parkour 2 的两轮共 66 个候选。41 个仅用地面作为脚底支撑，全部未通过 KSO。25 个尝试改变脚底支撑，5 个最终收敛。新轮成功的 g22、g26 都先把箱子暂放矮桌，双手撑桌后把脚换到桌面，再抓箱子。两场景的几何和终态约束不同，跨场景结果支持测试这种策略，不能直接推出它在 Parkour 1 的成功率。[新轮 g22 的说明](../results/md_astra_campaign/parkour_pick_place_2/job_52686782_7_codex_astra/gen_22/attempts/novelty_1/resample_1/patch_1/llm_response.txt)
- Parkour 2 还存在复现口径疑点。本地实际提示要求箱子最终接触高桌，论文附录 B.1 文字写落地，而同文图 7 图注写远桌。应以作者使用的任务资产、终态定义和对应场景编号核对，单凭附录文字尚不能决定更改哪个目标。[本地任务提示](../results/md_astra_campaign/parkour_pick_place_2/job_52686782_7_codex_astra/gen_26/attempts/novelty_1/resample_1/patch_1/headless_prompt.md#L153) · [论文附录 B](https://arxiv.org/html/2606.06139#A2)

## 通过运动学检查后的两种结果

**Move Through Clutter** 新轮 14 个生成候选中，4 个为重复计划，另 10 个全部通过 KSO。TO 有 4 个只留下临时结果，5 个未达到数值收敛容差，但按本地物理检查有效且到达任务目标，只有 g9 达到论文比较所用的收敛判据。若将这九个一并记作模型生成了错误接触，就会把三个不同结果混在一起。[g7 物理检查反馈](../results/md_astra_campaign/move_through_clutter/job_52686782_5_codex_astra/gen_7/results/metrics.json) · [g9 收敛结果](../results/md_astra_campaign/move_through_clutter/job_52686782_5_codex_astra/gen_9/results/metrics.json) · [论文有效计划判据](https://arxiv.org/html/2606.06139#S4.SS1)

**Banana** 新轮 g19 的轨迹通过本地物理检查并到达目标，TO 未收敛。直接子节点 g25 的修改说明提出增加两个双脚支撑阶段以减小运动突变。新计划仍通过 KSO，但 TO 耗尽迭代后，模式 15 的左踝连杆穿入矮桌 3 cm，模式 22 的左踝关节超过限位 0.03 rad。该修改没有保住父节点的物理有效性。单次结果不能孤立证明具体哪个新增阶段导致穿透。[g19 指标](../results/md_astra_campaign/banana_real/job_52686782_0_codex_astra/gen_19/results/metrics.json) · [g25 修改说明](../results/md_astra_campaign/banana_real/job_52686782_0_codex_astra/gen_25/attempts/novelty_1/resample_1/patch_1/llm_response.txt) · [g25 指标](../results/md_astra_campaign/banana_real/job_52686782_0_codex_astra/gen_25/results/metrics.json)

## 可检验的下一步

第一项实验可固定 Parkour 1 的场景、目标、求解预算与随机种子，在当前 g21 路线和显式登矮桌再下到目标侧的路线之间做配对的前缀求解，对照首次不可行模式与脚底偏差。另一项可直接对 Clutter 已保存且 KSO 通过的候选复核 TO 停止原因与容差。后续对照 Qwen 时，可给两模型相同父计划和原始反馈，分别记录是否修改失败接触、修改后断点是否后移、最终 TO 是否收敛。本次仅分析现有结果。
