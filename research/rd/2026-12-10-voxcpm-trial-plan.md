# 试装方案 · VoxCPM 上 5090 主机（方案 A：ComfyUI 节点）

> 2026-12-10 20:5x｜Owner 选定方案 A｜R&D（session-ff065aa9）｜**未花现金**
> 目标：解决 TTS 选型（现用 IndexTTS-2.5，0.45 秒/字），验证 VoxCPM2 的零样本音色克隆能否替/补现配音线。

## 1. 环境核对（已实测）

| 项 | 要求 | 5090 主机（192.168.178.104） |
|---|---|---|
| 显卡 | ≥8GB 显存（2B ~8G） | RTX 5090 34.2GB，满足 |
| Python | 3.10–<3.13 | 3.12 ✓ |
| torch | ≥2.5 | 2.11.0+cu130 ✓ |
| CUDA | ≥12.0（50 系建议 12.8+） | cu13.0 ✓ |
| ComfyUI | — | 0.47.0，Manager V3.41 ✓ |
| 许可 | Apache-2.0 商用 | ✓ |

**节点**：[wildminder/ComfyUI-VoxCPM](https://github.com/wildminder/ComfyUI-VoxCPM)（523★，Apache-2.0，支持 VoxCPM1.5/2，TTS/零样本克隆/节点内 LoRA）。
**发现**：ComfyUI-Manager registry（6063 包）里有 `ComfyUI-VoxCPM`，可走 Manager API 远程装，无需 Windows 登录。

## 2. 安装步骤（已做 / 待做）

- ✅ 已做：`POST /api/manager/queue/install` 提交安装请求 → **HTTP 200，已入队 1 项**（未执行，`is_processing=false`，对生产零影响）。
- ⏳ 待做（需要执行会话给「无任务窗口」）：
  1. `POST /api/manager/queue/start` → 开始在 5090 主机上 clone 仓库 + pip 装依赖（预计 2–5 分钟，取决于主机出网速度）。
  2. `GET /api/manager/queue/status` 等 done。
  3. `POST /api/manager/reboot` 重启 ComfyUI（**会杀正在跑的任务，必须空窗**；legacy 模式用 `os.execv` 原地重启，约 10–30 秒）。
  4. 验证：`GET /object_info` 出现 `VoxCPM*` 节点；`/api/manager/queue/status` 正常。

## 3. 模型与尺寸

- VoxCPM 0.5B ≈1.4GB、1.5（800M）≈1.6GB、2B ≈4GB，均 **<5GB**（CFO 限额内，不用特批）；首次使用节点自动下载（HF/ModelScope）。
- 建议先用 **VoxCPM1.5** 试（6GB 显存、RTF 0.15 on 4090，5090 更快），效果好再上 2B。

## 4. A/B 验证计划（0 现金）

素材（已有）：`assets/voices/owner/v1-ref-clean.wav`、`mother.wav`（婆婆）、`boss.wav`、`woman.wav`。
文本：生活真相旁白 2 句 + 搞笑线台词 2 句（各 10–20 字）。
对照：同文本同参考音色，**IndexTTS-2.5（:7860） vs VoxCPM**，看：
1. 音色相似度（人耳盲听为主，若有条件算 speaker embedding 余弦）；
2. 自然度/情绪（`assets/voices/` 里已有"情绪向"样本可对）；
3. 中文韵律与多音字；
4. RTF 与显存峰值（`/system_stats` 采样）。
**判据**：盲听 A/B 至少 3/4 人觉得 VoxCPM 不差、且音色更像参考样本，才值得进产线候选。

## 5. 风险与回退

- **pip 依赖冲突**：节点 requirements 可能升级 ComfyUI 环境的 transformers 等 → 高风险，务必在空窗装，并先记现有版本；回退靠 Manager 卸载 + 重启。
- **重启中断生产**：只能空窗做；执行会话定时间。
- **主机出网**：GitHub/HF 若不通，改 ModelScope 手动下模型（需 Owner/IT 登 Windows）。
- **回退命令**：Manager 卸载 `ComfyUI-VoxCPM` → `/api/manager/reboot`；若 ComfyUI 起不来，Windows 端手动回滚（`custom_nodes` 删目录、pip 还原）。
- **与 LinSeek 冻结无关**：本方案不出图，只做 TTS，不违反 D-20261210-03。

## 6. 成本

0 现金；GPU 峰值 <10GB、总时长约 5–10 分钟（装+重启+试听）；模型下载 1.4–4GB 存储（主机磁盘，需先确认余量）。
