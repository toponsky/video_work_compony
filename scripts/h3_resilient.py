#!/usr/bin/env python3
"""H3 抗重启出片：ComfyUI 会被别的会话/看门狗重启（队列+历史一起清空），
h3_director 等 history 会永久挂住。本脚本直接复用 h3_director.graph()，
自己提交/轮询/重投，job 从队列和历史里同时消失就重投（最多 4 次/镜）。

用法：python3 scripts/h3_resilient.py --slug 20261208-c04-yoga [--shots 1,2,3]
"""
import argparse, importlib.util, json, os, sys, time, urllib.request, uuid

# --- GPU 互斥闸（2026-12-07 Owner 批方案 A；见 scripts/gpu_gate.py）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate
except Exception:
    gpu_gate = None

ROOT = "/Users/yimingliu/视频翻拍公司"
HOST = "http://192.168.178.104:8188"

spec = importlib.util.spec_from_file_location("h3d", os.path.join(ROOT, "scripts/h3_director.py"))
h3d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h3d)


def get(url, timeout=60):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.load(r)


def post(url, obj, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def queue_ids():
    try:
        d = get(HOST + "/queue", timeout=45)
    except Exception:
        return None
    ids = [it[1] for it in d.get("queue_running", [])] + [it[1] for it in d.get("queue_pending", [])]
    return ids


def hist_entry(pid):
    try:
        d = get(HOST + "/history/" + pid, timeout=45)
    except Exception:
        return None
    return d.get(pid)


def download_outputs(entry, out_path):
    for node in (entry.get("outputs") or {}).values():
        for f in (node.get("videos") or []) + (node.get("gifs") or []) + (node.get("images") or []):
            q = "filename=%s&subfolder=%s&type=%s" % (
                urllib.parse.quote(f["filename"]), urllib.parse.quote(f.get("subfolder", "")),
                urllib.parse.quote(f.get("type", "output")))
            urllib.request.urlretrieve(HOST + "/view?" + q, out_path)
            return True
    return False


def render_one(shot, stills, clips, prompt_text, attempts=4, per_attempt_s=1800):
    out = os.path.join(clips, "c%02d.mp4" % shot["i"])
    if os.path.exists(out) and os.path.getsize(out) > 10_000:
        print("SKIP c%02d (%d B)" % (shot["i"], os.path.getsize(out)), flush=True)
        return True
    log = []
    for k in range(1, attempts + 1):
        try:
            img = h3d.upload(os.path.join(stills, shot["anchor"]))
            g = h3d.graph(img, None, prompt_text, 704, 1280, shot["seed"],
                          "dsh/yoga_c%02d_a%d_%s" % (shot["i"], k, uuid.uuid4().hex[:6]))
            g["131"]["inputs"]["value"] = float(shot["seconds"])
            pid = post(HOST + "/prompt", {"prompt": g})["prompt_id"]
        except Exception as e:
            print("c%02d a%d submit failed: %s" % (shot["i"], k, e), flush=True)
            log.append({"attempt": k, "result": "submit_fail", "err": str(e)[:200]})
            time.sleep(20)
            continue
        print("c%02d a%d submitted %s" % (shot["i"], k, pid[:8]), flush=True)
        t0 = time.time()
        while time.time() - t0 < per_attempt_s:
            time.sleep(12)
            e = hist_entry(pid)
            if e is not None:
                st = e.get("status", {}).get("status_str")
                if st == "success":
                    ok = download_outputs(e, out)
                    print("c%02d a%d success dl=%s" % (shot["i"], k, ok), flush=True)
                    log.append({"attempt": k, "result": "success", "pid": pid, "dl": ok})
                    if ok:
                        _write_log(clips, shot["i"], log)
                        return True
                    break
                if st == "error":
                    print("c%02d a%d error" % (shot["i"], k), flush=True)
                    log.append({"attempt": k, "result": "error", "pid": pid})
                    break
            ids = queue_ids()
            if ids is not None and pid not in ids and e is None:
                print("c%02d a%d vanished (comfy restart/interrupt)" % (shot["i"], k), flush=True)
                log.append({"attempt": k, "result": "vanished", "pid": pid})
                break
        else:
            print("c%02d a%d timeout" % (shot["i"], k), flush=True)
            log.append({"attempt": k, "result": "timeout", "pid": pid})
        time.sleep(25)
    _write_log(clips, shot["i"], log)
    return False


def _write_log(clips, i, log):
    with open(os.path.join(clips, "c%02d.attempts.json" % i), "w") as f:
        json.dump(log, f, ensure_ascii=False, indent=1)


def main():
    if gpu_gate and not gpu_gate.acquire("comfy"):
        sys.exit(9)
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", default="20261208-c04-yoga")
    ap.add_argument("--shots", default="")
    a = ap.parse_args()
    d = os.path.join(ROOT, "content/output", a.slug)
    stills, clips = os.path.join(d, "anchors"), os.path.join(d, "clips")
    os.makedirs(clips, exist_ok=True)
    SHOTS = [
        {"i": 1, "anchor": "a1.png", "seconds": 7, "seed": 20261208},
        {"i": 2, "anchor": "a1.png", "seconds": 6, "seed": 20261209},
        {"i": 3, "anchor": "a1.png", "seconds": 6, "seed": 20261210},
        {"i": 4, "anchor": "a2.png", "seconds": 6, "seed": 20261211},
        {"i": 5, "anchor": "a3.png", "seconds": 5, "seed": 20261212},
        {"i": 6, "anchor": "a3.png", "seconds": 7, "seed": 20261213},
        {"i": 7, "anchor": "a1.png", "seconds": 6, "seed": 20261214},
    ]
    want = [int(x) for x in a.shots.split(",") if x.strip()] or [s["i"] for s in SHOTS]
    ok = 0
    for s in SHOTS:
        if s["i"] not in want:
            continue
        p = os.path.join(clips, "c%02d.mp4.prompt.txt" % s["i"])
        txt = open(p, encoding="utf-8").read()
        print("== c%02d (%ss, anchor=%s)" % (s["i"], s["seconds"], s["anchor"]), flush=True)
        if render_one(s, stills, clips, txt):
            ok += 1
    print("DONE ok=%d/%d" % (ok, len(want)), flush=True)


if __name__ == "__main__":
    import urllib.parse
    main()
