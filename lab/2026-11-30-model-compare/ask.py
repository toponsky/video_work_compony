#!/usr/bin/env python3
"""同一份 brief，分别问 Gemini / Claude / DeepSeek-pro，产出可执行的 take spec。

用法：python3 lab/2026-11-30-model-compare/ask.py --model gemini|claude|deepseek
产物：
  lab/2026-11-30-model-compare/out/<model>/response-<n>.txt   原始回复（审用）
  lab/2026-11-30-model-compare/out/<model>/spec.json          过闸门的 spec
  content/lab-<model>.json                                    产线输入（h3_take.py 用）
"""
import argparse, base64, json, os, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAB = os.path.join(ROOT, "lab", "2026-11-30-model-compare")
FRAMES = [os.path.join(LAB, "frames", f) for f in ("f_0.3.png", "f_3.0.png", "f_7.0.png", "f_11.0.png")]
BRIEF = open(os.path.join(LAB, "brief.md"), encoding="utf-8").read()

GEMINI_KEY = os.environ["GEMINI_KEY"]
CLAUDE_KEY = os.environ["CLAUDE_KEY"]
DEEPSEEK_KEY = os.environ["DEEPSEEK_KEY"]

MODELS = {
    "gemini": "gemini-3.1-pro-preview",
    "claude": "claude-opus-5-5",
    "deepseek": "deepseek-v4-pro",
}


def http_json(url, payload, headers, timeout=300):
    # 本机 python 没有 CA 根证书，统一走 curl（实测可用）
    cmd = ["curl", "-sS", "-m", str(timeout), "-X", "POST", url]
    for k, v in headers.items():
        cmd += ["-H", f"{k}: {v}"]
    cmd += ["--data-binary", "@-"]
    p = subprocess.run(cmd, input=json.dumps(payload).encode(), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"curl {p.returncode}: {p.stderr.decode()[:400]}")
    body = p.stdout.decode()
    if not body.strip().startswith("{"):
        raise RuntimeError(f"bad response: {body[:400]}")
    return json.loads(body)


def b64(p):
    return base64.b64encode(open(p, "rb").read()).decode()


def call_gemini(parts_text, images):
    parts = []
    for p in images:
        parts.append({"inline_data": {"mime_type": "image/png", "data": b64(p)}})
    parts.append({"text": parts_text})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.7, "maxOutputTokens": 8192}}
    r = http_json(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODELS['gemini']}:generateContent?key={GEMINI_KEY}",
        body, {"Content-Type": "application/json"})
    cand = r["candidates"][0]
    txt = "".join(p.get("text", "") for p in cand["content"]["parts"])
    return txt, r.get("usageMetadata", {})


def call_claude(content_blocks):
    body = {"model": MODELS["claude"], "max_tokens": 8192,
            "messages": [{"role": "user", "content": content_blocks}]}
    r = http_json("https://api.anthropic.com/v1/messages", body,
                  {"x-api-key": CLAUDE_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    txt = "".join(b.get("text", "") for b in r["content"] if b.get("type") == "text")
    return txt, r.get("usage", {})


def call_deepseek(messages):
    r = http_json("https://api.deepseek.com/v1/chat/completions",
                  {"model": MODELS["deepseek"], "messages": messages, "temperature": 0.7, "max_tokens": 8192},
                  {"Authorization": f"Bearer {DEEPSEEK_KEY}", "Content-Type": "application/json"})
    return r["choices"][0]["message"]["content"], r.get("usage", {})


def extract_json(txt):
    blocks = re.findall(r"```(?:json)?\s*(.+?)```", txt, re.S)
    cands = blocks + [txt]
    for c in cands:
        c = c.strip()
        i, j = c.find("{"), c.rfind("}")
        if i < 0 or j <= i:
            continue
        try:
            return json.loads(c[i:j + 1])
        except Exception:
            continue
    return None


def gate(spec_path):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "check_spec.py"), spec_path],
                       capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(MODELS))
    ap.add_argument("--tries", type=int, default=3)
    a = ap.parse_args()
    name = a.model
    outdir = os.path.join(LAB, "out", name)
    os.makedirs(outdir, exist_ok=True)

    text = BRIEF
    images = FRAMES if name in ("gemini", "claude") else []
    if name == "deepseek":
        text += ("\n\n（说明：你收不到图像，只能读逐字稿和上面的画面事实。"
                 "请只依据文字信息完成故事分析和 spec。）")

    if name == "claude":
        blocks = [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": b64(p)}} for p in images]
        blocks.append({"type": "text", "text": text})
    if name == "deepseek":
        messages = [{"role": "user", "content": text}]

    spec = None
    for attempt in range(1, a.tries + 1):
        t0 = time.time()
        if name == "gemini":
            raw, usage = call_gemini(text, images)
        elif name == "claude":
            raw, usage = call_claude(blocks)
        else:
            raw, usage = call_deepseek(messages)
        secs = round(time.time() - t0, 1)
        open(os.path.join(outdir, f"response-{attempt}.txt"), "w", encoding="utf-8").write(raw)
        print(f"[{name}] attempt {attempt}: {len(raw)} chars, {secs}s, usage={usage}", flush=True)
        spec = extract_json(raw)
        if not spec:
            err = "没有解析出合法 JSON"
        else:
            spec["slug"] = f"lab-{name}"
            tmp = os.path.join(ROOT, f"content/lab-{name}.json")
            json.dump(spec, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            rc, out = gate(tmp)
            print(f"[{name}] gate rc={rc}\n{out}", flush=True)
            if rc == 0:
                json.dump(spec, open(os.path.join(outdir, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(f"[{name}] PASS → {tmp}", flush=True)
                return
            err = out
        fb = ("你上一版没有通过产线闸门，问题如下：\n" + err +
              "\n\n请修正后**只输出完整 JSON**（不要解释、不要省略字段）。")
        if name == "gemini":
            text = text + "\n\n---\n" + fb
        elif name == "claude":
            blocks.append({"type": "text", "text": fb})
        else:
            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": fb})
    print(f"[{name}] FAILED after {a.tries} tries", flush=True)
    sys.exit(1)


if __name__ == "__main__":
    main()
