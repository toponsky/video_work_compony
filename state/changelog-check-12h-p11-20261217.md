# changelog · check_12h.py P-11（未采到 ≠ 0 播放）· 2026-12-17 01:28

- 背景：审查部 01:18 指出 `state/12h-checks.md` 00:39/00:45/00:46 三轮 c19（12-16 12:30 发）写「播放 0 → 正常」——实为 `UNVERIFIED_SPH_DOWN`（sph 300342，00:21/00:36 两次 snapshot 拒绝采），0 是空占位；且中台 0 由 `sync_company` 标题匹配 bug 造成（P-12）。
- 修复（`scripts/check_12h.py`）：
  1. 新增 `snap_status()` 读 `state/views-12h.log` 最近一行（UNVERIFIED_SPH_DOWN / NO_NEW / OK）。
  2. `v in (0,None)` 且 `snap==UNVERIFIED_SPH_DOWN` → verdict=**未核（数据缺：UNVERIFIED_SPH_DOWN；sph 300342 未采到，0 为占位）**，不计异常。
  3. `v==0` 且已采到（snap OK）且有基线 → **异常: 真 0 播放（需复看内容+发布）**，计异常。
  4. 基线 n=0 → 不再默判「正常」；无数据 → 不可判定。
  5. 行尾加 `[snap=…]`；异常计数逻辑同步。
- 台账更正：`state/12h-checks.md` 三轮 c19 行改「播放未采到（0 占位）/ 未核…」+ 文末「2026-12-17 01:30 更正」块。
- 干跑验证：`python3 scripts/check_12h.py --slugs c19-deposit --dry` → 「→ 未核（数据缺：UNVERIFIED_SPH_DOWN；sph 300342 未采到，0 为占位）  [snap=UNVERIFIED_SPH_DOWN]」，异常 0。
- 待开发部：P-12（`sync_company` 标题前 12 字匹配漏配 → 用 slug/ID/发布时间/模糊 + 人工核对 + 回补已发片）；P-13（判点表加 `data_ok`/`match_method`/`raw_views`）。
