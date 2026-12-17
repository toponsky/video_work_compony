# 12-17 c24 事故：ego 瞬时失败被误判 NO_LOGIN → 走降级（视频号缺）；API 补 sph 成功（ego 误判第 2 次，分开于 300342）

> 记录：发布班 8ae86b4b｜2026-12-17 18:14 UTC｜同案：`state/incidents/2026-12-17-c23-ego-false-degrade.md`｜决策：`state/decisions.md` D-20261217-39｜日志：`logs/publish-all-2026-12-17-slot4-sph-backfill.log`、`state/publish-channels.log`

## 一、时间线（UTC）
- **17:48** 双路预核：`preflight_sph` OK；`sph_api_precheck` = `API_OK`（authKey=yes/uin=1420403308）；precheck 1 可发/0 坏；gate_align 1 OK/0 FAIL；c24 闸 OK（审查部 22:16:02、sha `7232abc6cde6`）。
- **18:00:36** 18:00 档 `--slots 4,5` 首发：preflight 全部失败（`NO_LOGIN / AUTH_FAIL`；实际 ego 瞬时失败误判，非 300342）→ 告警「视频号登录失效，发布无法进行」→ 降级分支。
- **18:01:42 / 18:02:21 / 18:02:22** dy / xhs 成功；queue slot4 = `published_partial`（pub_at 18:02:22）；中台 id 100 partial（platforms=[douyin,xhs]）；告警「【缺视频号】…已降级发布」（文案硬写 300342，误）。
- **18:02/18:03/18:07 / 18:04:14** preflight 复检 OK；CFO 18:07:07 `sph_api_precheck` = API_OK；17:40 keepalive sph OK → 证明登录正常（ego 误判）。
- **18:04:41–18:05:55** 发布班 `publish_all.py --slot 4 --day 2026-12-17 --platforms sph`（API 直发）→ **sph 成功 18:05:55**，clipKey `15078780541639396545`。
- **18:05:54** queue slot4 → `published` @18:05:54；ledger `c24|2026-12-17|channels success`；中台 id 100 → `published`、platforms union `[sph,douyin,xhs]`（PATCH merge）。
- **18:06–18:08** `verify_platforms --day 2026-12-17 --no-email` = **4 已发 / 0 未齐 / ALL_OK**；`audit_backend_count --day 2026-12-17 --no-email` = **后台 4 = 中台 4 / 配对 4 / 重复 0**（首次 audit 遇 ego nodejs 退出，清 space 后重试通过）。
- **18:09:03** 更正告警已入 `state/alerts.log`：「【更正】c24 视频号已补发成功（18:05:55）——18:00 告警系 ego 误判，无需扫码」（内容含 actual sph at、API_OK、preflight 18:02/18:03/18:07 OK）。
- **18:14** 12h 时点：c24 从 sph **18:05:55** 起算 → **12-18 06:05:55**（≈06:06）。

## 二、根因（与 300342 分开记；同 c23）
1. **ego 瞬时失败被误判 NO_LOGIN**：18:00 首发 `daily_publish` 的 API 尝试/preflight 遇 ego nodejs 抖动 → 打印 `NO_LOGIN 所有 profile 均未登录` → 直接降级；真实登录态 18:02–18:07 全程 OK，18:05:55 API 补发一次成功。
2. **告警/note 硬写 300342**：降级文案「视频号 300342 失效」与实际不符（本次仍是 ego 误判）。
3. **诱因**：18:00 窗口与 YouTube 上传/AI label 操作抢 ego（CFO D-20261217-38 已记：pilot03 AI use 点击时 ego 空间被 `sph-publish-Profile2` 占用）；与 12:53 c23 同模式，属第 2 次。

## 三、处置/教训
- 已补 sph（API 直发，不碰 ego）；只补 sph，未重发 dy/xhs（ledger 去重）。
- 教训：**发布日 18:00 窗口优先，其他 ego 任务（YouTube 上传/AI label、告警轮、保活）让路**；发布前 17:50 双路预核（preflight + API）保留。
- 修法同 c23 incident：ego 错误不直接降级（等待 20–30s 重试 1 次 + preflight 复检）；`preflight_sph.py` 给 EGO_ERR 独立退出码；降级文案按实际原因写，不硬编码 300342；ego 探测/操作串行。
- 12-17 终态：4 条全三平台齐 + slot5 空（lf03 deferred）。

## 四、待办
- 开发部：按 c23+c24 两次事故修「ego 误判降级」（建议见 c23 incident §三）；
- 18:45 终核（`schedule-23b56145`）复跑 verify/audit 报新 CFO；
- 12h 判点：RPPI 22:57 / wrapfilm 22:58 / c23 00:57 / **c24 06:05:55**。

## 追加：P0 修（2026-12-17 18:30，开发部/我）—— ego 误判不再先降级
- CFO D-20261217-40：`EGO_FALSE_ALARM + API_OK` → 等 20–30s，`publish_sph_api` 直发重试 **1–2 次**（`_ego_api_retry`，tries=2/wait=25s）→ 成功 → `EGO_FALSE_ALARM_RECOVERED` **不写 partial、不降级、不发扫码告警**；API 不 OK 或重试仍败 → 才降级 + 扫码告警
- 桩测（`scripts/tests/test_ego_false_alarm.py`，全 PASS）：
  ① 假 ego 无判定 → preflight **exit 3**、输出含 `EGO_ERR`、**不含 300342**（重试 2 次）
  ② 假 ego 返回 `300342` → **exit 2** + `LOGIN_REQUIRED`/扫码文案
  ③ ego 误判告警文本 → **不含「扫码」**、含 `API_OK` 证据
  ④ 真登录失效告警 → 含「请扫码」
  ⑤ 桩 API 成功 → `_ego_api_retry` 返回 True（主流程 return → 不降级）
  ⑥ 桩 API 失败 → 返回 False（才走降级）
  ⑦ 源码顺序断言：`EGO_FALSE_ALARM_RECOVERED`/`API_RETRY_FAIL_ALL` 均在 `SPH_SKIPPED`（降级）之前
- owner：开发部（我）｜ETA：**12-17 18:35 已上线**（早于 12-18 08:30 要求）｜commit：f63285b + 后续

## 追加：3 个调用方按新 exit 码修（2026-12-17 18:32，CFO P0）
- `views_12h_snapshot.py`：文本判据（`"300342" in out or "ERROR" in out`）→ **`sph_state_from_rc(rc)`**：rc0 OK｜rc2 未核(sph 300342)｜rc3 未核(ego 不可用；可先 sph_api_precheck 记「ego(API_OK)」仍 SKIP)｜其他 未核；**rc!=0 一律 SKIP 不写 jsonl**
- `heartbeat.py`：`sph_preflight_kind(rc,out)`：ok/login/ego/unknown；**ego/unknown → 先 sph_api_precheck：API_OK → 不告警（say 留痕）；API 不 OK → 告警文案「ego 异常、先 sph_api_precheck」不叫扫码**；真 login 才发「需扫码」；`check_sph_skipped` 改 `rc==0`
- `daily_publish.py` L855：降级告警正文分因（真 300342 才写「300342 失效」；ego 重试仍败写「ego 重试仍败（API 复检曾 OK）；不是登录失效，无需鸣总操作」）
- 桩测：`scripts/tests/test_ego_false_alarm.py` 扩到 **10 项 PASS**（⑧views_12h rc 三态 ⑨heartbeat kind 三态 ⑩旧文本判据已清）
- owner：开发部（我）｜ETA：**18:32 已上线（< 19:00 硬线）**

## 追加：2 个 fail-open 边角补掉（2026-12-17 18:50，CFO P0）
- `views_12h_snapshot.py` `except → _sph_ok=True` 改为 **False + note「preflight 异常（未核）」**（fail-closed；异常绝不写 jsonl）
- `heartbeat.py` preflight `except: pass` → **不落 `_still`**：先 `sph_api_precheck`，API_OK→不告警；否则归 `_ego_unknown`（告警「登录通道异常」不叫扫码）
- 桩测 10 → **12 项 PASS**（⑪ preflight 抛异常 → SKIP 不写 jsonl；⑫ preflight 抛异常 → 无「登录失效/扫码」告警、落 `login-ego-unknown`）
- **P0 关（2026-12-17 18:55 CFO 复核）**：`119321a` 两处 fail-open 复核源码 + 独立复跑桩测 **12/12 PASS**；D-40（ego 误判不先降级）/ D-41（3 调用方按 rc）全关；20:35 快照按新判据；12-18 08:30 起新路径
