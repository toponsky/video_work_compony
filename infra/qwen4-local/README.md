# Qwen4-35B-A3B 本地部署（算力面 192.168.178.104）

> 建立于 2026-12-04，模型开源当天。
> 目标机器：Windows 主机，RTX 5090（31.8 GiB 显存 / 68 GB 内存），同时跑 ComfyUI :8188。

## 1. 能不能在 LM Studio 里跑

**不能（2026-12-04 核实）**，三个独立证据：

1. `lmstudio.ai/models` 模型目录里没有 Qwen4，只有 Qwen3.8-27B；
2. 没有 `lmstudio-community/Qwen4-*` 的 build；
3. LM Studio 自带的 llama.cpp runtime（2.31.2）架构表停在 `qwen35moe`，加载会报
   `unknown model architecture`。LM Studio 的 runtime 和应用是分开升级的，更新应用没用。

上游 llama.cpp 是 2026-12-03 才合的 Qwen4 支持（PR #33626，release **b12969**），
LM Studio 要等下一轮 runtime 更新（一般 1–2 周）。**等它不如直接用 llama.cpp。**

## 2. 用 llama.cpp 跑（今天就能跑）

### 2.1 下载

1. llama.cpp 按 GPU 出包，b12969 及以上：
   - https://github.com/ggml-org/llama.cpp/releases/tag/b12969
   - 取 `llama-b12969-bin-win-cuda-13.5-x64.zip`（本机 torch 是 cu130，配上）
   - **还要取 `cudart-llama-bin-win-cuda-13.5-x64.zip`**，解压到同一目录，否则缺 DLL 起不来
2. 模型（Unsloth 动态量化）：`unsloth/Qwen4-35B-A3B-GGUF`
   - **UD-Q4_K_XL**：下载 36.2 GB，上卡 24.7 GB，5090 实测 168 t/s（开 MTP 224 t/s），准确率 95.0%
   - 备选 UD-IQ4_XS：下载 32.0 GB，上卡 20.5 GB，准确率 95.2%，上下文余量更大
   - 解压后是 `-00001-of-00002` / `-00002-of-00002` 两个分片，llama.cpp 只指第一个

磁盘先留 80 GB（压缩包 + 解压 + cudart）。

### ⚠️ 分片**不能**合并

两个分片不是同一个文件的字节切片，是**两个独立的 GGUF**（2026-12-04 直接读文件头核实）：

| | 张量数 | 内容 | 字节数 |
|---|---|---|---|
| `-00001-of-00002` | 911 | 主干 + MoE + 小的 `ple_*` 层，架构 `qwen4exp` | 24,719,106,144 |
| `-00002-of-00002` | 1 | 只有 `per_layer_token_embd.weight`（engram 表） | 11,520,258,240 |

llama.cpp 靠 `-00001-of-00002` 这个**文件名**去自动找下一片。用 `copy /b` 或 `cat`
拼成一个文件，它就找不到那张 engram 表，加载报 missing tensor。

已经合并了的，不要重下——如果当初是纯二进制拼接，按 24,719,106,144 这个边界切回来即可，
见 `restore-gguf-shards.ps1`。

### 2.2 启动

双击 `run-qwen4.bat`（先按里面的路径改两行），或手工：

```bat
llama-server.exe -m <Q4_K_XL 第一个分片.gguf> ^
  --spec-type draft-mtp --spec-draft-n-max 2 ^
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU ^
  -c 32768 -ngl 99 --host 0.0.0.0 --port 8080 ^
  --temp 1.0 --top-p 0.95 --top-k 20
```

**命门是 `-ot per_layer_token_embd=CPU`**：Qwen4 带一张 20B 的 N-gram 表（engram，
Q4_K_XL 里占 11.5 GB），只做查表不参与矩阵乘。不把它踢到内存，24.7+11.5=36.2 GB
在 32 GB 卡上必然 OOM。踢到内存后：显存 24.7 GB + 内存 11.5 GB，剩 7 GB 给 KV cache。

### 2.3 起之前先腾显存

```bash
curl -X POST http://192.168.178.104:8188/free \
  -H "Content-Type: application/json" \
  -d '{"unload_models":true,"free_memory":true}'
```

**LLM 和 ComfyUI 不能同时满载**：LLM 占 24.7 GB，只剩 7 GB，图/视频生成跑不动。
错峰使用——白天 LLM 做文本，晚上 ComfyUI 出片。

## 3. 与 DeepSeek V4 Pro 的盲测（待模型跑通后执行）

目的：决定它能不能接公司的一部分文本活，接哪一部分。

- 同一批任务（剧本段落、分镜描述、封面文案）分别走 DeepSeek V4 Pro 和本地 Qwen4，
  输出去标识后交叉评，只看质量不看来源。
- 记录：耗时、输出质量分、人工修改率。
- 结论落 `state/decisions.md`，附一份对比样本。

不做完这一步，不拿它替任何生产环节。

## 4. 参考

- 模型卡 https://huggingface.co/Qwen/Qwen4-35B-A3B
- Unsloth 运行指南（含 5090 实测速度表）https://unsloth.ai/docs/models/qwen4
- vLLM Day-0 https://vllm.ai/blog/2026-12-04-qwen4-35b-a3b
- GGUF 仓库 https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF

## 变更日志

- 2026-12-04 建立；核实 LM Studio 不支持、llama.cpp b12969 支持。
