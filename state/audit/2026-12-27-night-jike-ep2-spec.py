#!/usr/bin/env python3
"""季可 集2《出门》spec 构建（2026-12-27 23:30 夜班 · e8f56624；12-30 s4 备料）

依据：demands/2026-12-26-jike-ep2.md（8 镜 40.0s；同 3 角色 + 1 场景；换任务=出门）
      demands/2026-12-27-tonight.md（#3 备料；同集1 口径；0–2 新图；12-30 18:00 s4）
      集1 终版 spec content/2026-12-28/20261228-remake-jike-ep1.json（结构 / prompt 模板 / 0 字口径）
      集1 06-qc（审查部 4+4=8 遍裁；s7「季可？」×4 / s8「即刻。」×4）
口径：s7/s8 沿用集1 终版 4+4（demand 12-26 写 8+8=16 遍 → 以集1 已批 4+4 为准，避 ASR 循环）；
      首帧复用集1 6 张（s2=m02/s3=m03/s5=m05/s6=m06/s7=m07/s8=m08）+ 新出 2 张（s1 妈拎包门口 / s4 季可弯腰系鞋带）= 0–2 新图内。
"""
import json, hashlib, os

ROOT = "/Users/yimingliu/视频翻拍公司"
E1 = "content/output/20261228-remake-jike-ep1"
E2 = "content/output/20261230-remake-jike-ep2"
OUT = os.path.join(ROOT, "content/2026-12-30/20261230-remake-jike-ep2.json")

BASE = (
    "integrated_multimodal_description: single continuous take, slow gentle push-in, medium shot, one clean frame, no cuts. "
    "3D Chinese comic-drama look: stylized 3D cartoon characters with clean rendering, soft skin shading, big expressive eyes, NOT 2D hand-drawn, NOT live action. "
    "Same three characters in every shot, faces and outfits identical to the reference images. "
    "Characters: mother (45-50, short curly hair, purple knit sweater under a floral print apron, quick-tempered), "
    "Jike (20-25, grey hoodie, big over-ear headphones, deadpan), older sister (18-22, high ponytail, light blue denim jacket over a white tee, arms crossed, sarcastic). "
    "Set: a Chinese apartment living room; the wooden front door and a small shoe cabinet are on one side, and the living room has a grey sofa, a wooden dining table with home-cooked dishes, "
    "a rice cooker without any logo, a wall-mounted TV with a BLANK glowing screen with NO readable text or numbers, shelves with a potted plant, warm ceiling lamp. "
    "Staging: medium shot, camera slowly pushes in (gentle push-in); only the current speaker moves their lips, the other characters stay silent with closed mouths and only small silent reactions; keep lips and face fully visible. "
    "Continuity: same three characters, same outfits, same room and warm lighting in every shot; no on-screen text, no subtitles, no logo, no watermark, no readable numbers, no brand names. "
    "Scene: living room and entryway, warm light. "
)

SHOTS = [
    dict(n=1, dur=5.0, line="季可，出门了！",
         action="Mom stands at the doorway holding a bag, turns her head toward the living room and calls loudly.",
         ff=f"{E2}/firstframes/s01.png", voice="mother-tight", seed=88630001,
         extra="妈拎着包站在门口，回头冲客厅喊，催季可出门. Only the mother speaks: her mouth opens and moves clearly for the whole line; the handbag is plain with no logo; she stands safely, comically impatient, not threatening. At 00:00.20: <d>[Chinese] 季可，出门了！</d> Say it once, natural Mandarin; nothing else is spoken."),
    dict(n=2, dur=3.5, line="即刻。",
         action="The son sits on the sofa in headphones, eyes on his phone, answers without moving.",
         ff=f"{E2}/firstframes/s02.png", voice="boss-tight", seed=88630002,
         extra="季可戴着耳机窝在沙发上，眼睛不离手机，头也不抬地应了一声. Only Jike speaks: his mouth opens and moves clearly; he keeps his eyes on the phone. At 00:00.20: <d>[Chinese] 即刻。</d> Say it once, natural Mandarin; nothing else is spoken."),
    dict(n=3, dur=4.0, line="车要开了！",
         action="Mom keeps one hand on her hip, lifts her wrist to check her watch and stomps her foot, shouting to hurry him.",
         ff=f"{E2}/firstframes/s03.png", voice="mother-tight", seed=88630003,
         extra="妈一只手叉腰，抬起手腕看表，急得跺脚，冲客厅大喊；手表表盘空白无数字. Only the mother speaks: her mouth opens and moves clearly for the whole line; she keeps one hand on her hip and lifts her wrist to check her watch, stomping her foot. At 00:00.20: <d>[Chinese] 车要开了！</d> Say it once, natural Mandarin; nothing else is spoken."),
    dict(n=4, dur=4.0, line="鞋带系上就走。",
         action="The son bends down to tie his shoelace, hands pause on the shoe, and he answers lazily.",
         ff=f"{E2}/firstframes/s04.png", voice="boss-tight", seed=88630004,
         extra="季可弯腰系鞋带，手在鞋上停住，懒懒地回了一句. Only Jike speaks: his mouth opens and moves clearly; his hands stay frozen on the shoe. At 00:00.20: <d>[Chinese] 鞋带系上就走。</d> Say it once, natural Mandarin; nothing else is spoken."),
    dict(n=5, dur=6.0, line="不是说即刻吗？怎么还在原地？",
         action="Sister stands arms crossed, glances toward the doorway then back at him, and teases him.",
         ff=f"{E2}/firstframes/s05.png", voice="mm-lively", seed=88630005,
         extra="姐抱着胳膊，先朝门口方向瞟了一眼，又转头看季可，开口吐槽. Only the sister speaks: her mouth opens and moves clearly for the whole line; Jike keeps his mouth closed and his eyes on the phone. At 00:00.20: <d>[Chinese] 不是说即刻吗？怎么还在原地？</d> Say it once, natural Mandarin; nothing else is spoken."),
    dict(n=6, dur=3.5, line="即刻。",
         action="The son answers without looking up at all.",
         ff=f"{E2}/firstframes/s06.png", voice="boss-tight", seed=88630006,
         extra="季可头也不抬地回了一句. Only Jike speaks: his mouth opens and moves clearly; he keeps his eyes on the phone. At 00:00.20: <d>[Chinese] 即刻。</d> Say it once, natural Mandarin; nothing else is spoken."),
    dict(n=7, dur=8.0, line="季可？季可？季可？季可？",
         action="Sister puts her hands on her hips and shouts his name four times, faster each time.",
         ff=f"{E2}/firstframes/s07.png", voice="mm-lively", seed=88630007,
         extra="姐叉腰连喊四遍，一遍比一遍快. Only the sister speaks: her mouth opens and moves clearly for each of the four calls, with a clear pause between calls; she keeps her hands on her hips and faces the camera. At 00:00.20: <d>[Chinese] 季可？季可？</d> then after a pause <d>[Chinese] 季可？季可？</d> Say it four times, natural Mandarin; nothing else is spoken."),
    dict(n=8, dur=6.0, line="即刻。即刻。即刻。即刻。",
         action="The son answers four times, evenly spaced; at the last beat he lifts his eyes and freezes.",
         ff=f"{E2}/firstframes/s08.png", voice="boss-tight", seed=88630008,
         extra="季可连答四遍，最后抬眼定格. Only Jike speaks: his mouth opens and moves clearly for each of the four answers, evenly spaced; at the last beat he lifts his eyes and freezes with his mouth closed. At 00:00.20: <d>[Chinese] 即刻。即刻。</d> then after a short pause <d>[Chinese] 即刻。即刻。</d> Say it four times, natural Mandarin; nothing else is spoken."),
]

def sha16(p):
    fp = os.path.join(ROOT, p)
    if not os.path.exists(fp):
        return None
    return hashlib.sha256(open(fp, "rb").read()).hexdigest()[:16]

shots = []
t = 0.0
for s in SHOTS:
    prompt = BASE + s["extra"]
    shots.append({
        "n": s["n"], "dur": s["dur"], "start": round(t, 3), "end": round(t + s["dur"], 3),
        "frames": int(round(s["dur"] * 24)),
        "line": s["line"], "action": s["action"],
        "first_frame": s["ff"], "voice": s["voice"],
        "prompt": prompt, "h3_prompt": prompt,
        "seed": s["seed"], "native": False, "ref": s["ff"],
    })
    t += s["dur"]

firstframes_sha = {}
for s in SHOTS:
    h = sha16(s["ff"])
    firstframes_sha[f"s{s['n']:02d}"] = h or "待出"

refs_sha = {
    "R1": sha16(f"{E2}/refs/R1-mom.png"),
    "R2": sha16(f"{E2}/refs/R2-jike.png"),
    "R3": sha16(f"{E2}/refs/R3-sister.png"),
    "R4": sha16(f"{E2}/refs/R4-scene.png"),
}

lines = [s["line"] for s in SHOTS]
spec = {
    "slug": "20261230-remake-jike-ep2",
    "type": "remake",
    "badge": "搞笑",
    "title": "季可 集2 出门（3D 漫剧 40s 8 镜）",
    "hook": "季可出门",
    "hook_sec": 3.0,
    "hook_line": "季可，出门了！",
    "reveal_line": "不是说即刻吗？怎么还在原地？",
    "end_hook": "不是说即刻吗？怎么还在原地？",
    "last_shot_type": "揭底",
    "cta_line": "",
    "duration_target": 40.0,
    "note": (
        "2026-12-27 23:30 夜班（e8f56624）备料·落 spec（12-30 s4 候选；demand `demands/2026-12-26-jike-ep2.md`）。"
        "8 镜 40.0s = 5.0/3.5/4.0/4.0/6.0/3.5/8.0/6.0；3D 漫剧 + audio_drive；每镜单说话人 + 1 轨 VO；slow gentle push-in 8/8；"
        "同 3 角色（妈 mother-tight / 季可 boss-tight / 姐 mm-lively）+ 同 1 客厅场景；只换任务=出门。"
        "首帧：复用集1 6 张（s2=m02 4d8de333 / s3=m03 9c127f1c / s5=m05 dde5f1dd / s6=m06 7db94057 / s7=m07 e5e5a360 / s8=m08 56585264，sha 一致）"
        "+ 新出 2 张（s1 妈拎包门口 / s4 季可弯腰系鞋带；LinSeek --ref R1/R2 锁脸；$0.0889）= 2 新图（0–2 内）。"
        "复用集1 refs 4（定妆 3 + 场景 1，sha 一致）。"
        "**遍数：s7「季可？」×4 + s8「即刻。」×4 = 8 遍**（沿用集1 审查部已批 4+4 终版口径；demand 12-26 写 8+8=16 遍 → 集1 实测 8 遍会 ASR 循环（0.444/0.308），"
        "故按集1 4+4 收口；如审查部/CFO 要 16 遍请回告，改 s7/s8 line+VO 即可）。"
        "标题「季可出门」4 字 0–3.0s；reveal/end_hook=「不是说即刻吗？怎么还在原地？」（s5）；"
        "台词全重写（LCS vs 原片 ASR 最长 2 字，0 处 ≥8）；无字/无屏幕数字/无品牌/无水印；家庭冲突仅喜剧夸张，不家暴/不辱骂/不摔物伤人。"
        "待：新 2 张 4 类核 + 审查部 复看 + 值班 G0 → 12-28 夜/12-29 产（h3_audio_drive 8 镜；VO 8 条本地 TTS）→ 装/QC/审查部签 → 12-30 s4；test_only 同集1。"
        "首帧 s1/s4 新出时间 2026-12-27 23:3x；图账 12-27 = $0.0889（2 张）。"
    ),
    "shots": shots,
    "remake": {
        "source": "《「马上马上马上」》1:27（赞 1,208 / 评 70 / 藏 707 / 转 319）；ID 6b2bdfef；素材 `research/refs/2026-12-25-rednote-mashang.asr.txt`",
        "source_id": "6b2bdfef",
        "source_url": "research/refs/2026-12-25-rednote-mashang.asr.txt",
        "source_asr": "research/refs/2026-12-25-rednote-mashang.asr.txt",
        "source_duration": 87.2,
        "source_reversal": [60.0, 87.2],
        "our_reversal": [26.0, 34.0],
        "our_reversal_note": "结尾轰炸（s7 26–34 姐喊「季可？」×4 + s8 34–40 季可答「即刻。」×4 = 8 遍；按集1 审查部批 4+4 口径，避 ASR 循环）",
        "our_shots": 8,
        "our_mean_shot_s": 5.0,
        "our_duration_s": 40.0,
        "cut_map": [5.0, 8.5, 12.5, 16.5, 22.5, 26.0, 34.0],
        "cut_map_note": "7 切点 5/8.5/12.5/16.5/22.5/26/34；8 镜 5/3.5/4/4/6/3.5/8/6=40.0s；每镜 1 句 1 人",
        "fictional_note": "剧情虚构演绎 · AI 生成（3D 漫剧；家庭冲突仅喜剧夸张，不家暴/不辱骂/不摔物伤人）",
        "bgm": "无 BGM（或自制 ACE-Step；无原片音轨）",
        "series": "季可 3D 漫剧 系列 · 集2《出门》（集1 `20261228-remake-jike-ep1` 12-28 s4；同 3 角色 + 同 1 场景；只换任务）",
        "refs": {f"s{s['n']:02d}": s["ff"] for s in SHOTS},
        "refs_reuse": {
            "from": "content/output/20261228-remake-jike-ep1/refs/",
            "R1-mom": f"{E2}/refs/R1-mom.png",
            "R2-jike": f"{E2}/refs/R2-jike.png",
            "R3-sister": f"{E2}/refs/R3-sister.png",
            "R4-scene": f"{E2}/refs/R4-scene.png",
        },
        "rewritten_lines": lines,
        "refs_sha": refs_sha,
        "firstframes_sha": firstframes_sha,
        "firstframes_reuse": {
            "s02": "集1 m02 (4d8de33376cc8d5c)", "s03": "集1 m03 (9c127f1c01432a59)",
            "s05": "集1 m05 (dde5f1dda02ff242)", "s06": "集1 m06 (7db94057a80354a5)",
            "s07": "集1 m07 (e5e5a36007f0d066)", "s08": "集1 m08 (56585264824b2bb1)",
        },
        "firstframes_new": {"s01": "妈拎包站门口（--ref R1-mom）", "s04": "季可弯腰系鞋带（--ref R2-jike）"},
        "loop_note": "镜7 喊「季可？」×4 + 镜8 应「即刻。」×4 = 8 遍（按集1 终版 4+4；集1 实测 8 遍 ASR 0.444/0.308 不稳；字幕：喊=「季可」，应=「即刻」分清；ASR 同音注：即刻≈即可，以字幕为准）",
    },
    "demand": {
        "signal": "原片收藏型（藏 707 / 转 319 / 赞 1,208）；谐音梗+重复轰炸 低制作成本；集1 已签（12-28 s4）",
        "evidence": "L1：《「马上马上马上」》1:27；赞 1,208/评 70/藏 707/转 319；demands/2026-12-26-jike-ep2.md；集1 同结构",
        "evidence_level": "L1",
        "test_only": True,
    },
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(spec, f, ensure_ascii=False, indent=1)
print("WROTE", OUT)
for s in shots:
    print(f"s{s['n']}: {s['dur']}s {s['start']}–{s['end']} ff={s['first_frame']} prompt_len={len(s['prompt'])} line_len={len(s['line'])}")
print("firstframes_sha:", firstframes_sha)
print("total dur", sum(s["dur"] for s in shots))
