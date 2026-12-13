#!/usr/bin/env python3
"""ego lite 残留 task space 检查 / 清理（2026-12-10 CFO 要求：心跳与发布后不留 tab）。

用法：
  python3 scripts/ego_spaces.py            # 列出当前 agent 创建的 space
  python3 scripts/ego_spaces.py --count    # 只输出数量（心跳/自检用）
  python3 scripts/ego_spaces.py --close    # 关掉所有 agent 创建的 space（keep:false）
  python3 scripts/ego_spaces.py --close --keep sph-login-qr   # 保留指定 space（扫码登录恢复用）

退出码：0 = 无残留；1 = 有残留；2 = ego 调用失败
"""
import json, subprocess, sys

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
  const mine = arr.filter(s => (s.createdBy === "agent" || s.createdBy == null)
                                && (!PREFIX || String(s.name || "").startsWith(PREFIX))
                                && !KEEP.includes(String(s.name || "")));
  const done = [];
  for (const s of mine) {
    try { await completeTaskSpace(s.id ?? s.taskId, { keep: false }); done.push(s.name); }
    catch (e) { done.push(s.name + ":fail"); }
  }
  console.log("CLOSED:" + JSON.stringify(done));
})().catch(e => console.log("SPACES_ERR:" + String(e).slice(0, 200)));
'''


def run(js, timeout=120):
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=timeout)
    return (r.stdout or "") + (r.stderr or "")


def main():
    prefix = ""
    keep = []
    for i, a in enumerate(sys.argv):
        if a == "--prefix" and i + 1 < len(sys.argv):
            prefix = sys.argv[i + 1]
        if a == "--keep" and i + 1 < len(sys.argv):
            keep = [x.strip() for x in sys.argv[i + 1].split(",") if x.strip()]
    if "--close" in sys.argv:
        js = (CLOSE_JS.replace("__PREFIX__", prefix)
                      .replace("__KEEP__", json.dumps(keep, ensure_ascii=False)))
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
        print(f"CLOSED {len(done)}: {', '.join(done[:10])}")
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
