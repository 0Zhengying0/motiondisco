# Vega 上 Ollama 的 GPU 探测超时

2026-12-07，Astra 作业 `52686782_6` 在 `gn16` 使用 CPU 计算 embedding。原作业发现设备的 90 秒里，显存采样共 18 次，均为 0/40960 MiB。同节点的 `_5` 分到另一张 A100，同时遇到相同的三次超时。`_7` 在 `gn37` 成功使用 CUDA。[原作业启动日志](../logs/md-astra-52686782_6.ollama.log) · [GPU 采样](../logs/md-astra-52686782_6.gpu.jsonl)

## 节点对照实测

同日下午，分别在原 GPU 分配 `52687731`（gn16）和 `52687732`（gn37）中运行独立诊断子进程。探测使用集群 Ollama 的共享可执行文件和 cuda_v13 后端，保留 Slurm 设置的 GPU 可见性。启动测试使用本机临时端口、离线模式和详细日志，读到 `system_info` 即结束子进程。两组均未加载模型。表中为单次墙钟时间，诊断环境未逐项复制训练作业环境。

| 操作 | gn16 | gn37 |
|---|---:|---:|
| 打开驱动库、执行 cuInit 和 cuDeviceGetCount | 0.024 秒，1 张卡 | 0.023 秒，1 张卡 |
| 打开同一 CUDA 后端文件并读取前 832 字节 | 13.5194 秒 | 0.0001 秒 |
| 无模型 llama-server 启动，等待 system_info | 70 秒内无输出，诊断主动结束 | 0.135 秒 |
| llama-server --list-devices --offline --verbose 首次输出 A100 | 63.723 秒 | 0.446 秒 |

两处读取的文件均为 `/ceph/hpc/software/ollama/lib/ollama/cuda_v13/libggml-cuda.so`，挂载类型为 Ceph。两处打开文件都不足 0.1 毫秒。gn16 的动态加载器诊断中，子进程阻塞在对该文件的 `read`，内核等待点为 `folio_wait_bit_common`；另一次普通设备枚举还观测到 `ceph_mdsc_wait_request`，随后成功返回 A100。

## 解释

Ollama 0.32.3 在 Linux 上给每个后端的初次探测 30 秒。探测先启动无模型子进程并等它输出系统信息，再枚举设备。若初次探测结束时设备列表为空，这个服务进程也会将初始探测标记为完成。gn16 的复测证明，共享 CUDA 后端的文件读取可以在申请模型显存之前阻塞，并使设备探测超过此时限。原作业未记录系统调用，三种后端各自阻塞的具体文件，以及 Ceph 客户端、网络、存储服务对延迟的贡献均未测定。[探测时限与状态缓存](https://github.com/ollama/ollama/blob/v0.32.3/discover/runner.go) · [探测子进程启动顺序](https://github.com/ollama/ollama/blob/v0.32.3/discover/llama_server.go)
