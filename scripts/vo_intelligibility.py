#!/usr/bin/env python3
"""逐句口播可懂度表（2026-12-17 立，给新闻组 RPPI 口播做体检）

输入：一个目录（含 vo-0x*.wav）+ 一张逐句表（vo-lines.md，含 | 文件 | 文本 | 列）
做法：每句单独跑 whisper（默认 medium，单句超时 180s），用「最佳窗口相似度」与该句文本比。
输出：Markdown 表 + JSON。**只给证据，不改任何阈值**。

用法：
  python3 scripts/vo_intelligibility.py --dir content/output/20261217-news-rppi/vo-handoff \
      --lines vo-lines.md --out content/output/20261217-news-rppi/vo-handoff/vo-intelligibility.md
"""
import argparse, glob, importlib.util, json, os, re, subprocess, sys, tempfile, time

spec = importlib.util.spec_from_file_location(
    "mvl", os.path.join(os.path.dirname(os.path.abspath(__file__)), "mv_lyric_qc_chunked.py"))
mvl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mvl)  # 复用 best_sim / norm / to_simplified


def parse_lines(md_path):
    rows = []
    for ln in open(md_path, encoding="utf-8"):
        # 新闻组格式：name|role|text（12-23 起 vo-lines.txt）
        if "|" in ln and not ln.strip().startswith("|"):
            bits = [b.strip() for b in ln.split("|")]
            if len(bits) >= 3:
                name, text = bits[0], bits[2]
                cand = name if name.endswith(".wav") else name + ".wav"
                rows.append({"file": cand, "text": text})
                continue
        if not ln.strip().startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        files = [c for c in cells if re.search(r"vo-\d.*\.wav", c)]
        if not files:
            continue
        text = cells[-1]
        name = re.search(r"vo-\d[^`]*\.wav", files[0]).group(0)
        rows.append({"file": name, "text": text})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--lines", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="medium")
    ap.add_argument("--timeout", type=int, default=180)
    a = ap.parse_args()

    rows = parse_lines(os.path.join(a.dir, a.lines))
    tmp = tempfile.mkdtemp(prefix="voqc_")
    results = []
    for i, r in enumerate(rows, 1):
        wav = os.path.join(a.dir, r["file"])
        out_dir = os.path.join(tmp, f"s{i:02d}")
        t0 = time.time()
        asr, err = "", ""
        if not os.path.exists(wav):
            err = "missing_file"
        else:
            try:
                subprocess.run(["whisper", wav, "--model", a.model, "--language", "zh",
                                "--output_format", "txt", "--output_dir", out_dir,
                                "--condition_on_previous_text", "False"],
                               timeout=a.timeout, check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                t = glob.glob(os.path.join(out_dir, "*.txt"))
                asr = open(t[0], encoding="utf-8").read().strip() if t else ""
            except subprocess.TimeoutExpired:
                err = f"timeout>{a.timeout}s"
            except subprocess.CalledProcessError as e:
                err = f"error:{e.returncode}"
        sim = mvl.best_sim(r["text"], asr) if asr else 0.0
        results.append({"file": r["file"], "text": r["text"], "asr": asr,
                        "sim": round(sim, 3), "error": err, "secs": round(time.time() - t0, 1)})

    bad = [x for x in results if x["sim"] < 0.9]
    out = {"model": a.model, "dir": a.dir, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "note": "只读证据：不设阈值、不改判据；sim<0.90 标黄供人工抽听", "rows": results}
    json.dump(out, open(a.out.replace(".md", ".json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    lines = ["# 逐句口播可懂度表", "",
             f"- 模型：**{a.model} = 粗筛**（D-20261214-19，不是判据）｜medium：**未核**｜生成：{out['generated_at']}｜句数：{len(results)}",
             f"- ⚠️ 相似度 <0.90 的句子：**{len(bad)}** 句（供人工抽听，不是结论）", "",
             "| # | 文件 | sim | 原文本 | ASR 转写 | 备注 |", "|---|---|---|---|---|---|"]
    for i, x in enumerate(results, 1):
        mark = "⚠️" if x["sim"] < 0.9 else "✅"
        lines.append(f"| {i} | `{x['file']}` | {x['sim']} {mark} | {x['text']} | {x['asr'] or '—'} | {x['error'] or ''} |")
    open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"done: {len(results)} 句, <0.90 = {len(bad)}")
    for x in results:
        print(f"  {x['sim']:.3f} {x['file']}  {x['asr'][:40]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
