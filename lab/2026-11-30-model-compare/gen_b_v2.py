#!/usr/bin/env python3
"""B（Gemini）的加长版：台词从 5 句扩到 8 句，加内容不加长单句。

背景：IndexTTS 原来的参考音色 63% 是静音，模型照抄节奏 → 说话一顿一顿。
已换 woman-tight / mother-tight 参考（压掉长停顿），实测语速 0.30 秒/字，句间停顿 0.12 秒。
8 句 × 平均 5 字 = 40 字 ≈ 12 秒语音 + 0.84 秒停顿 ≈ 12.8 秒，正好卡 13.4 秒以内。
"""
import base64, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAB = os.path.join(ROOT, "lab", "2026-11-30-model-compare")
KEY = os.environ["GEMINI_KEY"]
MODEL = "gemini-3.1-pro-preview"

prev = json.load(open(os.path.join(ROOT, "content/lab-gemini.json"), encoding="utf-8"))

prompt = f"""你上一版写的一镜到底短剧 spec 已经出片了，产线结论是：故事和节奏都对，但**说话一顿一顿**，而且只有 5 句、总时长没吃满。

现在要你把它扩成 8 句，规则变了，请严格按新规则重写。

## 上一版（你要保留它的故事骨架，不要推倒重来）

- 头钩：{prev['hook']}
- 尾钩：{prev['end_hook']}
- 场景：{prev['take']['scene']}
- 台词：{' / '.join(l['line'] for l in prev['take']['lines'])}
- 动作：{prev['take']['action']}

## 新规则

1. **必须 8 句**，每句 **4–8 个汉字**，全部台词合计 **≤ 40 个汉字**（硬上限）。
2. **加戏 = 加新内容，不是把原句拉长**。禁止把「少了两百块」改成「少了两百块钱我数过三遍」这种注水。
   要加就加新的信息量，例如：婆婆先找由头 / 媳妇亮出具体证据 / 婆婆反咬一口 / 媳妇收尾的最后一击。
   每一句都要推进冲突，不能有两句在说同一件事。
3. **节奏常数（实测）**：0.30 秒/字 + 每句停顿 0.12 秒；总语音时长必须落在 **11.5–13.4 秒**，估算值写进 `est_seconds`。
   不给产线加速的机会（超过 13.8 秒会被 atempo 压，超过 14.2 秒直接拒片）。
4. 音色只能用：年轻女人 `assets/voices/woman-tight.wav`，老年女人 `assets/voices/mother-tight.wav`。
5. 仍然是一镜到底：一个场景 `{prev['take']['scene']}`、一张首帧、一段连续动作、一个固定机位。
6. `prompt` 必须重新写，并且**必须把两个人并排锁定在画框内**：
   写清「both women framed from knees up, both faces fully inside the frame, no person cropped by the frame edge」，
   不要写「面对面侧脸」这种容易把脸推到画框外的构图。
7. `action` 要覆盖 8 句的全程：从媳妇开口，到婆婆反咬，到媳妇拿走钱/证据收口，写成一段连续物理动作。
8. seed 固定 73000101，denoise 0.85。
9. `two_shot: true` + `drive_note`，逐句写明谁说话（woman 说第 1/3/5/7 句，mother 说第 2/4/6/8 句，或你自己安排但要写清）。

## 输出

只输出一个 JSON，字段与上一版完全一致（slug 写 `lab-gemini-v2`），`analysis` 里用 `what_i_changed` 说明新增的三句各加了什么信息。
"""


def call(parts):
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": 8192}}
    cmd = ["curl", "-sS", "-m", "300", "-X", "POST",
           f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}",
           "-H", "content-type: application/json", "--data-binary", "@-"]
    p = subprocess.run(cmd, input=json.dumps(body).encode(), capture_output=True)
    return json.loads(p.stdout.decode())


r = call([{"text": prompt}])
txt = "".join(x.get("text", "") for x in r["candidates"][0]["content"]["parts"])
os.makedirs(os.path.join(LAB, "out/gemini"), exist_ok=True)
open(os.path.join(LAB, "out/gemini/response-v2.txt"), "w", encoding="utf-8").write(txt)
i, j = txt.find("{"), txt.rfind("}")
spec = json.loads(txt[i:j + 1])
spec["slug"] = "lab-gemini-v2"
out = os.path.join(ROOT, "content/lab-gemini-v2.json")
json.dump(spec, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("lines:", " / ".join(f"{l['line']}({l['speaker']})" for l in spec["take"]["lines"]))
print("chars:", sum(len(l["line"]) for l in spec["take"]["lines"]), "est:", spec["take"].get("est_seconds"))
print(subprocess.run([sys.executable, "scripts/check_spec.py", out], capture_output=True, text=True).stdout)
