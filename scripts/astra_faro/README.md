# Astra 自主调用 FARO

在 motiondisco 根目录执行 `bash scripts/astra_faro/submit.sh` 会启动一次新实验。它生成只读输入快照，提交一个 GPU 数组和一个依赖整个数组结束的 CPU 汇总作业。脚本无需轮询。复查已有实验可直接打开对应运行目录中的 `summary.csv` 或 `summary.json`。如需重建汇总，可执行 `python3 "$run/source/summary.py" "$run" "$(cat "$run/array.id")"`。

## 方法

- 按 scripts/qwen_campaign.tsv 的 0、1、2、4、5、6、7、8 号场景运行，各自采用 default 初态和随机种子 42。排除额外的 climb_table_up_down_with_box。每场景独立占用一张 GPU、8 核 CPU、96 GB 内存，最多 8 小时，预留末尾 120 秒写盘，同时最多两个场景。首次通过即停止。连续四次无法取得有效模型响应时记录错误并结束该场景。
- 每轮独立调用 gpt-6.2-astra，推理强度 high。模型读取场景、自己的笔记和近期执行反馈，可以在持久化的隔离目录里自行写 Python、直接调用 FARO、反复求解、构造初值或批量提交候选。程序可读回之前的全部本场景验证记录。没有代数、岛屿、树节点分配、固定修改方式或原实验的候选排序。未提供历史实验轨迹。
- 原始场景、求解器代码和独立验收目录与生成程序分离。提交只接受 JSON 数据。每次验收使用原始场景和新的进程，同一接触计划全长求解 KSO 和 TO。Astra 可提供数值初值、时间和成本权重。默认令已有连续目标在 TO 中作为硬约束，允许选择原场景的目标设置，最终按相同标准独立复核。探索辅助程序可使用 CPU 物理计算，独立验收使用 FARO geometry 加速后端。加速后端只处理支持的几何计算。
- 原始首帧接触和最终离散目标均须满足。KSO 最大违反量不超过 0.01，TO 要求状态 0、最大违反量不超过 0.05、有限数据和正时间步。TO 每模式 20 段。验收原始完整状态误差小于 1e-5，连续目标逐分量满足场景容差加项目的 0.05 求解器余量。报告另存未经四舍五入的实际残差。
- 执行 trajectory_check 的动力学、关节、功率、摩擦、接触、滑移和 MuJoCo 回放穿透检查。阈值和最差位置保存在 report.json。这是对离散轨迹的物理检查，不包含闭环控制器跟踪或实机验证。
- box_stacking 只有高度评分。本实验定义首次成功为至少两层，最终顶面高于初始最高点，箱底到下方顶面形成以桌面为底的支撑链，手已释放该链。检查中心投影、面法向对齐、接触间隙不超过 2 厘米和末端平移速度不超过 0.05 米每秒。另存每个箱子的高度和支撑关系。

## 记录与口径

- `source/` 保存代码、任务表、提交版本、哈希和启动参数。`slurm-*.log` 和 `slurm.psv` 记录作业输出与最终资源账单。
- 场景目录中的 `scene.json`、`config.json`、`runtime.sha256`、`gpu.jsonl`、`timeline.jsonl`、`status.json` 和 `exit.json` 记录环境、资源采样和进度。首次通过后还生成 `first_success.json` 与指向验证目录的 `solution` 链接。
- `turns/轮号/` 保存 prompt.txt、answer.json、model.json、events.jsonl、action.py、执行日志、计时、FARO 辅助调用事件和反馈。模型返回公开策略依据、实验笔记、代码和接口可用的推理摘要。若接口未提供摘要，数组为空。没有模型内部思维链。`lab.tar.gz` 保存本地工作文件，不含可重新编译的求解器目录。
- `turns/轮号/候选号/` 保存 request.json、plan.json、ik_run.pkl、to_run.pkl、约束明细、阶段耗时与 report.json。失败时保留已生成的数据。只有 accepted=true 且两份求解结果齐全才计入汇总。只应读取可信运行生成的 pickle 文件。
- 首次成功用时从场景脚本启动算至完整验收返回，包含环境准备、编译、推理、求解及失败重试，排队时间另见 Slurm。first_experiment_s 单独扣除环境准备。未成功的首次数据留空，已消耗资源单列。一次模型调用为一次启动 Codex CLI 请求，失败和重试均计入，CLI 内部网络重试无法单独精确计数。接口未返回用量的请求单列，不补算令牌。缓存输入包含在输入令牌内，推理令牌包含在输出内。
- GPU 小时按分配时长折算，利用率和显存为作业内每 10 秒一次的采样。CPU 分配核时与实际 CPU 秒分列。实际进程 CPU 秒统计从 Python 控制程序启动到成功的自身及已结束子进程。Slurm TotalCPU 和账单包括准备与退出。若有 billing 资源权重，额外折算 billing 单位小时。没有可核验的货币单价或接口账单时金额留空。
- 每个场景只测一次至首次成功。结果可比较覆盖范围、求解时间、消耗及失败类型，无法单独证明树搜索对成功率的因果效应。

离线测试命令为 `python3 scripts/astra_faro/test_harness.py`。短 CPU 预检使用独立目录和静止叠箱负对照，不计入八场景数据。

## Banana 单场景 TO 重试

在仓库根目录执行以下命令可以生成新的输入和代码快照，并提交单卡作业。

```bash
run=$(bash scripts/astra_faro/prepare_banana.sh)
sbatch --parsable --array=0 --job-name=banana-to --time=04:00:00 --output="$run/slurm-%A_%a.log" "$run/source/worker.sbatch" "$run" banana-refine
```

初值来自作业 54356571_0 第 3 轮的最佳迭代，修复过程和诊断见快照的 `source/banana/`。求解器只读取其中的 `request.json`。第一次全程求解使用默认参数，失败后将初始障碍参数从 1 降到 0.01。仍未通过时，从原修复轨迹的最后两个阶段开始局部优化，必要时将窗口扩到最后四个阶段。每次拼接后用 0.01 重新求解全程。局部求解结果只能充当初值。每次全程验收均使用原始起点、14 个接触阶段、每阶段 20 个区间、硬终点和相同的 KSO、TO、物理判据。

`banana_real/status.json` 记录本次重试的时间和资源消耗，首次完整验收通过后写入 `first_success.json` 并创建 `solution` 链接。各阶段的 `performance.jsonl` 记录迭代残差，失败时 `terminal_constraints.json` 记录末端窗口内求解器报告的接触与碰撞约束，非线性不等式含松弛变量。独立物理回放另存。重试不发起模型调用，原 Astra 实验的时间和费用单独保留。

## Banana 接触计划迭代

从仓库根目录执行以下命令，提交一个最多运行 8 小时的单卡作业。

```bash
run=$(bash scripts/astra_faro/prepare_banana_search.sh)
job=$(sbatch --parsable --array=0 --job-name=banana-search --time=08:00:00 --output="$run/slurm-%A_%a.log" "$run/source/worker.sbatch" "$run" banana-search)
echo "${job%%;*}" > "$run/array.id"
```

- 默认读取 54356571_0 与 54423639_0 的 Banana 全程硬目标记录。可将两个场景目录依次传给准备脚本。输入快照为 `source/banana_history.json`。没有完整报告的计划仍可重试。
- Astra 每轮按优先级给出最多 3 个接触计划，只接受数据。控制程序检查初始接触、最终抓取、接触面和切换规则，跳过历史和本轮重复序列。近似计划复用对齐后的 KSO 关键帧，未通过时再尝试默认初值。每轮第一条通过 KSO 的计划进入全程 TO，失败后下一轮根据失败阶段、约束、残差和最佳迭代的物理检查调整接触计划。
- 保持原始起点、硬终点和每阶段 20 个区间。每条 TO 最多 450 次外迭代。若最佳原始残差仍大于 0.15 且最近 120 次改善不足 10%，则提前换计划。作业预留最后 120 秒写盘，连续 4 次模型调用失败后停止。
- `banana_real/status.json` 显示进度。`turns/轮号/候选号/feedback.json` 记录反馈。首次全程 TO 通过（状态 0，最终最大违反量不超过 0.05，终态迭代数据有限且时间步为正）后停止搜索，保留 `first_to.json` 和 `to_solution/`。独立物理和起终点复核另见 `to_solution/report.json`。仅 TO 通过时为 `to_passed`，完整验收通过时为 `success`，后者另存 `first_success.json` 和 `solution/`。
- 离线测试可用 `python3 -m unittest discover -s scripts/astra_faro -p 'test_*.py'`。
