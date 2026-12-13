# 视频号恢复 / 采集 / 公司表同步 复核（2026-12-13 22:12）

> 触发：22:03 恢复邮件《【视频翻拍公司】视频号已恢复，数据采集完成》（正文指向 `state/after-login.log`）。
> 复核人：IM 值守（session-0a6db0eb）。原则：**不信邮件结论，逐条对日志/台账/中台 API 复盘**。

## 一、逐条复核

| 项 | 邮件说法 | 实测 | 证据 |
|---|---|---|---|
| 扫码登录恢复 | 扫码成功 | ✅ 22:02:28 `preflight LOGIN_OK` | `state/sph-login-recover.log` |
| 补发 c17 | （未提） | ✅ 22:03:20 channels success | `state/publish-channels.log` / `publish-ledger.json` |
| 补发 dance v10 | （未提） | ⚠️ 22:03:52 首次 FAIL → ✅ **22:05:10 重试 success** | 同上（复盘里「v10 仍缺」是 22:03 快照，已过时） |
| 采集跑通 | 已跑通 | ✅ 22:03:52 rc=0（videos_new 1 / metrics 24 / curves 24）；22:11 复核采集 rc=0（再 +2 条：c17、v10 的 sph 行） | `state/after-login.log`、`/tmp/collect-verify-2206.log` |
| 数据入库 | 数据入库 | ✅ Pi `videos`/`video_metrics`/`retention_curves` 有数（c16 871 播 / 完播 0.3858；kettle 247 / 0.1579） | Pi `/opt/videostats/data/videostats.db` |
| 公司表同步 | 已同步 | ❌→✅ 原脚本对今日 4 条**全部没匹配上**，`/api/company` 12-13 `views=0`；修复后 **views=1118**，c16/kettle/c17/v10 全部回填 `video_id`，今日 5 条 sph 行 4 条补上 `slug` | `/api/company`、`/api/channel-stats?days=1` |

## 二、根因（两处，已修，均在 `scripts/sync_company.py`）

1. **`platforms` 类型**：`/api/company` 现在返回 **JSON 数组（list）**，脚本仍 `json.loads(...)` → TypeError 被 `except` 吞掉成 `plats=[]` → 没有 `video_id` 的条目永远匹配不上（老条目靠 `video_id` 直连更新，所以问题被掩盖）。
   修：str / list 两种都吃。
2. **补发超窗口**：视频号 18:00 批到 22:03/22:05 才补发，超出 ±15 分钟匹配窗 → c17/v10 永远配不上 sph 行。
   修：**sph（channels）行窗口放宽到 6h**，其它平台仍 15 分钟；标题 ≥3 字重合门禁保留。

## 三、验证

- `sync_company.py` rc=0，`updated 64`（修前 60）；before/after 全表 diff **只有 2 个字段**（c17/v10 的 `video_id`），无误配。
- `/api/company` 12-13：`n=4, views=0` → **`n=4, views=1118`**。
- `/api/channel-stats?days=1`：c16 871 ✅slug / c17 0 ✅slug / v10 0 ✅slug / kettle 247 ✅slug。

## 四、未闭合（不是本次邮件能覆盖的）

- **kettle 同 md5 双发**的第 2 条 sph（366 播）没有对应公司条目 → 该行 `slug` 仍 null；公司表 12-13 合计 1118 ≠ 实际 1484，**差值 366 就是这条重复发布**。属发布纪律问题（08:30 定时 + 08:34 手动双执行），非同步 bug。
- **21:50 定时采集连续第 3 天 300342**：登录保活未闭环（今天靠 22:02 人工扫码 + 看守补采救回），需查心跳方案 A。
- **preflight 留痕 0 条**（复盘 12-13 P0 计划 #1 的欠账）。
- `reviews/2026-12-13-review.md` 由复盘会话在写，其中「v10 仍缺」「/api/company views=0」两句是 22:03 快照，已由本次复核推翻。

done: 修 `scripts/sync_company.py`（platforms list 兼容 + sph 补发 6h 窗口）；复核采集/补发/同步；写本文件。
open: kettle 重复条归属（366 播）、21:50 采集 300342 根因、preflight 留痕。
next: 明早 07:00 `python3 scripts/preflight_sph.py` 复检；复盘会话按本文件更新 12-13 视图口径（1118 + 重复条 366 = 1484）。
