# 夜间批量流水线 + 早晨审查模式（2026-08 EP08 实测）

用户授权"你继续生成所有的 Act，我明天早上审查"时采用的自动化模式。目标：夜间无人值守跑完全部视频段，明早用户统一审查。

## 架构

```
epXX/scripts/night_pipeline.py      # 主流水线（断点续跑）
epXX/night_state.json               # 阶段状态（每阶段完成后写盘）
epXX/NIGHT_SUMMARY.md               # 完成总结（脚本自动生成）
~/.hermes/scripts/epXX_night_watchdog.py   # cron 看门狗（推送总结）
```

## 流水线脚本要点

- **阶段划分**：每幕 = 源图 → 反推自审 → H3。每阶段完成写 `night_state.json` 布尔标志（如 `act3_src_done` / `act3_rev_done` / `act3_h3_done`）
- **断点续跑**：`main()` 开头 `load_state()`，每阶段 `if not st.get('xxx_done'):` 才执行，完成后 `save_state(st)`——重跑自动跳过已完成阶段
- **幂等跳过**：提交前检查 `os.path.exists(local) and os.path.getsize(local) > 50000`，已存在的产出不重复提交（H3 重跑场景）
- **结尾自动生成总结**：遍历各幕各段文件，分幕列 ✅（含 KB 大小）/ ❌ 缺失，写入 `NIGHT_SUMMARY.md` 并 log

## 看门狗 cron（no_agent，零 token）

脚本逻辑（stdout 非空即发送，空即静默）：
1. 读 `night_state.json` + 统计 `video/ep08_a?_s0?.mp4` 数量
2. **完成**（act4_h3_done 或视频数达标）→ 输出 `NIGHT_SUMMARY.md` 内容（无总结文件则现场生成简版）
3. **超时**（>8h）→ 输出诊断：`pgrep -f night_pipeline.py` 进程存活、各阶段状态布尔、视频段计数
4. 未完成且未超时 → 不输出（静默）

cron 创建：
```
cronjob action=create no_agent=true script=epXX_night_watchdog.py \
  schedule="*/30 * * * *" name="epXX 夜间流水线看门狗" deliver=origin
```
注意：`script` 参数用**相对文件名**（相对 `~/.hermes/scripts/`），绝对路径会被拒绝。

## 🌟🌟 两个必踩的坑（EP08 首跑全中）

### 坑 1：源图没上传到 Windows input/ → H3 全报 Invalid image file

Qwen 源图生成后（scp 从 Windows output 拉回本地）**只是本地落盘**。H3/反推的 LoadImage 按**文件名**从 Windows `D:\Comfy_UI\ComfyUI\input\` 读图，本地有文件没用。

EP08 首跑症状：
```
[23:52:51] review saved: act4_sources.txt (0/6)      # 反推 0/6，因为图不在 input/
[23:52:51] ERROR submit ep08_a4_s01_h3: {'114': {'errors': [{'type': 'custom_validation_failed',
  'message': 'Custom validation failed for node', 'details': 'image - Invalid image file: ep08_a4_s01.png'}]}}
```

**修复**：源图阶段生成后立即 `scp source/ep08_a3_*.png source/ep08_a4_*.png liuyi@192.168.178.104:"D:/Comfy_UI/ComfyUI/input/"`。Act 1/2 手动流程没踩是因为人肉记得上传；脚本化时**必须在流水线里显式加这一步**。

### 坑 2：失败也被标记 done → "看似完成实为残缺"

`submit()` 返回 None（node_errors 非空）时，`if pid:` 分支跳过 wait，但阶段末尾**无条件** `st['xxx_done'] = True`。

EP08 首跑结果：状态文件全部 true（act3_h3_done/act4_h3_done 都是 true），但 video 目录只有 Act 2 的 6 段——**6/18**。看门狗按状态判断会误报完成。

**修复**：阶段内任一段提交失败（pid 为 None）或 wait 超时 → **不置 done 标志**，让重跑时重新提交该阶段。修复后重跑前**先核对 night_state.json**，把实际失败的阶段手动重置为 false（`act3_rev_done/act3_h3_done/act4_rev_done/act4_h3_done = False`），否则脚本会跳过。

### 坑 3：队列清理误删新任务（EP08 超分阶段实测）

换方案重跑时（如超分从整片→按幕→按小段），需要清掉队列里旧方案的 pending 任务。**`/interrupt` 只停当前 running 任务，pending 任务全留在队列里继续按序执行**——清 pending 用 `POST /queue/{prompt_id}`（body `{}`）。EP08 事故：清旧 Act 分段超分任务时用脚本**遍历删了所有 pending**，结果刚提交的 23 段新任务也在 pending 里被一并删光，白跑一轮重提。

**正确做法**：批量删除前用**任务 ID 白名单过滤**（只删已知旧方案的 prompt_id 集合），删完 `curl /queue` 核对 running/pending 数量与预期一致，再提交新任务。**判断"慢 vs 崩"**：监控 TIMEOUT 时先查 `/queue`（有 running 任务 = 还在跑，只是慢——SeedVR2 单段 5-12s 实测 20-25 分钟），再 `tasklist | findstr python`（进程没了 + HTTP:000 = 真崩，需重启，见 comfyui-troubleshooting）。

### 坑 4：history 逗号拼接 PID 查询无效（EP09 实测）

`GET /history/{pid1},{pid2},{pid3}`（逗号拼接多个 PID）返回空/永不 completed——监控脚本 `progress: 0/13` 卡到超时，任务其实早已全部完成。**必须逐 PID 单查** `GET /history/{pid}`，循环里对每个 pid 单独 curl（或 `?max_items=` 批量拉全表再本地过滤）。EP09 教训：手写监控用逗号拼接想省请求，结果 13 个反推任务全完成后监控仍 0/13，只能 kill 掉改单查重取。

### 坑 5：幂等跳过检查是全量重做的毒药（EP09 v2 重跑实测）🌟🌟

`os.path.exists(local) and getsize > 50000` 跳过逻辑对"同版本断点续跑"安全，但对"换了主模型/改了 prompt 的全量重做"是灾难：

- EP09 v2 用新主模型（非 pruned int8）重做 28 段，脚本发现 `video/ep09_*.mp4`（v1 旧文件同名）已存在 → **25/28 段直接跳过**，只生成了 3 个新命名的段（a2_s02a/b/c）就报"完成"
- 总结虚高：`glob('video/ep09_*.mp4')` 把 v1 旧文件也算进 "H3 段: 29/28"
- 源图同理：v1 旧 PNG 沿用，但 v2 prompt 改了（如 2.3 出车库方向、3.3 救猫改救孩子）——旧图配新 prompt 全错

**修复**：换方案/换模型全量重做前，① `mv video/ep09_*.mp4 video/v1_backup/`（归档旧视频）② `rm source/ep09_a[2-7]_*.png`（删需重生成的旧源图，保留 Act1 沿用图）③ `rm night_state_v2.json`（重置状态）。启动后核对**产出文件时间戳/计数**而非只信状态标志（`ls video/*.mp4 | wc -l` + `stat` 对比新旧 mtime）。

### 坑 6：超分延后到用户审核后（EP09 用户偏好）🌟

用户明确"不需要超分，等我全部审核通过再做超分"。流水线加 `--sr` 命令行开关：

```python
if not st.get('sr_v2_done') and '--sr' in sys.argv:
    # 超分 + 合并阶段
```

- 默认（无 `--sr`）：只跑 源图 → 反推自审 → H3，生成 NIGHT_SUMMARY 即结束
- 审核通过后：`python3 scripts/night_pipeline.py --sr` 续跑超分+合并（state 里 `sr_done` 未置，断点续跑天然支持）
- 汇总部分同步只报 H3 计数，超分行标注"待用户审核通过后执行（--sr）"，避免误报完成

### 坑 7：H3 主模型 pruned vs 非 pruned（EP09 用户决策）🌟

`minimax_h3_fl2va_pruned_int8_convrot`（剪枝版，EP08 默认）vs `minimax_h3_fl2va_int8_convrot`（非 pruned 完整版）。用户发现 EP09 动作少/人物漂移后选择**非 pruned 完整版**——完整版保留全部层，动作连贯性/角色一致性更好，代价是更慢、显存更高（5090 32G 实测可跑）。换模型重做时：`p['126']['inputs']['unet_name']` 指向非 pruned 文件名，同时**必须先清旧产出**（见坑 5），否则幂等跳过让新模型白换。Windows 上 4 个变体都在：`fl2va_int4` / `fl2va_int8`（非 pruned）/ `fl2va_pruned_int8` / `ref2va_pruned_int8`。

## 验证清单（启动后）

1. `process poll` 看脚本是否在跑、输出是否推进
2. 确认源图阶段结束后 Windows input/ 有文件：`ssh ... "dir /b D:\\Comfy_UI\\ComfyUI\\input\\ep08_a3_*"`
3. 看门狗测试：`python3 ~/.hermes/scripts/epXX_night_watchdog.py`——未完成应静默（exit 0 无输出）
4. 完成后 `ls video/ep08_a?_s0?.mp4 | wc -l` 应等于总段数，再信总结
