#!/usr/bin/env python3
"""ego lite 残留 task space 检查 / 清理（2026-12-10 CFO 要求：心跳与发布后不留 tab）。

用法：
  python3 scripts/ego_spaces.py            # 列出当前 agent 创建的 space
  python3 scripts/ego_spaces.py --count    # 只输出数量（心跳/自检用）
  python3 scripts/ego_spaces.py --close    # 关掉所有 agent 创建的 space（keep:false）
  python3 scripts/ego_spaces.py --close --keep sph-login-qr   # 保留指定 space（扫码登录恢复用）
  python3 scripts/ego_spaces.py --close --prefix dy-pub-      # 只关指定前缀（发布/预核清理请用这个）

R&D 手读保护（2026-12-18 CFO / D-20261218-0x）：
  `youtube-*` / `yt-*` 前缀的 space = R&D 手读（含 yt-pilot-02 shorts upload），**--close 一律跳过**（含 --force）；
  只有显式 `--include-rd` 才会清。发布/采集自动化前缀（sph-*/sph-api-*/sph-publish-*/sph-check-*/sph-apipre-*/
  dy-pub-*/xhs-*/ka-*/videostats-*/pf-*/sph-stats-company）照旧可清。

保护规则（2026-12-18 事故）：
  不带 --prefix 的全局 --close 在检测到发布/采集进程在跑时，**自动跳过这些进程正在用的 space 前缀**
  （dy-pub- / xhs-publish / sph-publish- / sph-api- / sph-apipre- / sph-check- / ka- / videostats- / pf-），
  避免把并发在飞的任务空间一起关掉（CC dy 08:33:05「Task space does not exist」= 另一会话的
  sph_api_precheck 全局清场把在飞的 dy-pub-* 关掉）。确实要强制全关加 --force。
  注意：sph-login-qr 默认会被关，等扫码恢复时务必带 --keep sph-login-qr。

退出码：0 = 无残留 / 已清；1 = 有残留；2 = ego 调用失败
"""
import json, re, subprocess, sys

JS = '''(async () => {
  const list = await listTaskSpaces();
  const arr = Array.isArray(list) ? list : (list?.spaces ?? []);
  const mine = arr.filter(s => (s.createdBy === "agent" || s.createdBy == null));
  console.log("SPACES:" + JSON.stringify(mine.map(s => ({ id: s.id ?? s.taskId, name: s.name }))));
})().catch(e => console.log("SPACES_ERR:" + String(e).slice(0, 200)));
'''

CLOSE_JS = '''(async () => {
  const list = await listTaskSpaces();
  const arr = Array.isArray(list) ? list : (list?.spaces ?? []);
  const PREFIX = "__PREFIX__";
  const KEEP = __KEEP__;   // 扫码登录恢复期间不许关掉登录页（关了扫了也不落 cookie）
  const ACTIVE = __ACTIVE__;   // 2026-12-18：无 --prefix 时，正在跑的发布/采集占用的前缀一律不关
  const PROTECT = __PROTECT__;   // 2026-12-18 CFO：R&D 手读 space（youtube-/yt-）永不清；除非 --include-rd
  const name = (s) => String(s.name || "");
  const agentOwned = (s) => (s.createdBy === "agent" || s.createdBy == null);
  const inScope = (s) => (!PREFIX || name(s).startsWith(PREFIX));
  const keptByActive = (s) => !PREFIX && ACTIVE.some(p => name(s).startsWith(p));
  const keptByProtect = (s) => PROTECT.some(p => name(s).startsWith(p));
  const mine = arr.filter(s => agentOwned(s) && inScope(s) && !KEEP.includes(name(s)) && !keptByActive(s) && !keptByProtect(s));
  const skipped = arr.filter(s => agentOwned(s) && inScope(s) && !KEEP.includes(name(s)) && (keptByActive(s) || keptByProtect(s)));
  const done = [];
  for (const s of mine) {
    try { await completeTaskSpace(s.id ?? s.taskId, { keep: false }); done.push(name(s)); }
    catch (e) { done.push(name(s) + ":fail"); }
  }
  if (skipped.length) console.log("KEPT_ACTIVE:" + JSON.stringify(skipped.map(s => name(s))));
  console.log("CLOSED:" + JSON.stringify(done));
})().catch(e => console.log("SPACES_ERR:" + String(e).slice(0, 200)));
'''

# (匹配正在跑的进程命令行, 该进程在飞的 space 前缀)
# 必须锚定行首（真正在跑的 Python/bash 进程 argv[0]），否则 `bash -c "sleep 900; python3 ..."`
# 这类等待/监控命令行会把「文本里提到脚本名」误判成正在发布（12-18 实测过）。
ACTIVE_RULES = [
    (r"^\S*(?:Python|python[0-9.]*)\s+\S*scripts/(?:daily_publish|publish_platform|publish_all|publish_sph_api|publish_douyin)\.py",
     ["dy-pub-", "xhs-publish", "sph-publish-", "sph-api-"]),
    (r"^\S*(?:Python|python[0-9.]*)\s+\S*scripts/sph_api_precheck\.py", ["sph-apipre-"]),
    (r"^\S*(?:Python|python[0-9.]*)\s+\S*scripts/preflight_sph\.py", ["sph-check-"]),
    (r"^\S*(?:Python|python[0-9.]*)\s+\S*scripts/platform_keepalive\.py", ["ka-"]),
    (r"^\S*(?:bash|sh)\s+\S*scripts/collect_video_stats\.sh", ["videostats-"]),
    (r"^\S*(?:Python|python[0-9.]*)\s+\S*scripts/collect_platform_fans\.py", ["pf-"]),
    (r"^\S*(?:Python|python[0-9.]*)\s+\S*scripts/(?:sph_stats_api|collect_sph_detail|collect_sph_retention|sph_delete_post)\.py",
     ["sph-stats-company", "sph-del-"]),
]


def _active_prefixes():
    """返回「现在有进程正在使用、全局 close 不许碰」的 space 前缀。"""
    try:
        out = subprocess.run(["ps", "-ax", "-o", "command"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return []
    pre = []
    for pat, pfxs in ACTIVE_RULES:
        if re.search(pat, out, re.M):
            for p in pfxs:
                if p not in pre:
                    pre.append(p)
    return pre


def run(js, timeout=120):
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=timeout)
    return (r.stdout or "") + (r.stderr or "")


RD_PROTECT = ["youtube-", "yt-", "yt_"]


def main():
    prefix = ""
    keep = []
    force = "--force" in sys.argv
    rd_protect = [] if "--include-rd" in sys.argv else RD_PROTECT
    for i, a in enumerate(sys.argv):
        if a == "--prefix" and i + 1 < len(sys.argv):
            prefix = sys.argv[i + 1]
        if a == "--keep" and i + 1 < len(sys.argv):
            keep = [x.strip() for x in sys.argv[i + 1].split(",") if x.strip()]
    if "--close" in sys.argv:
        active = [] if (force or prefix) else _active_prefixes()
        js = (CLOSE_JS.replace("__PREFIX__", prefix)
                      .replace("__KEEP__", json.dumps(keep, ensure_ascii=False))
                      .replace("__ACTIVE__", json.dumps(active, ensure_ascii=False))
                      .replace("__PROTECT__", json.dumps(rd_protect, ensure_ascii=False)))
    else:
        js = JS
    out = run(js)
    line = next((l for l in out.splitlines() if l.startswith(("SPACES:", "CLOSED:", "SPACES_ERR:"))), None)
    if not line:
        print("EGO_ERR 无输出：" + out.strip().splitlines()[-1][:160] if out.strip() else "EGO_ERR 空输出")
        sys.exit(2)
    if line.startswith("SPACES_ERR:"):
        print(line[11:][:200]); sys.exit(2)
    if line.startswith("CLOSED:"):
        done = json.loads(line[7:])
        kept = []
        m = next((l for l in out.splitlines() if l.startswith("KEPT_ACTIVE:")), None)
        if m:
            try:
                kept = json.loads(m[len("KEPT_ACTIVE:"):])
            except Exception:
                kept = []
        msg = f"CLOSED {len(done)}: {', '.join(done[:10])}"
        if kept:
            msg += f" | KEPT_ACTIVE {len(kept)}: {', '.join(kept[:8])}"
        print(msg)
        sys.exit(0)
    spaces = json.loads(line[7:])
    if "--count" in sys.argv:
        print(len(spaces))
        sys.exit(0 if not spaces else 1)
    print(f"agent space 残留 {len(spaces)} 个")
    for s in spaces[:20]:
        print("  -", s.get("name"), s.get("id"))
    sys.exit(0 if not spaces else 1)


if __name__ == "__main__":
    main()
