#!/usr/bin/env python3
"""12-08 搞笑《假装在练瑜伽》静帧：4 张锚点（躺吃 / 盘腿合十 / 低头看手机 / 躺回扣手机）。
scene+s04 客厅（同一间屋），char=comedy-diet 人物卡（同一人）。跳过已存在的文件。
"""
import os, subprocess, sys

ROOT = "/Users/yimingliu/视频翻拍公司"
SCENE = os.path.join(ROOT, "content/output/20261207-c02-weekend/stills/s04.png")
CHAR = os.path.join(ROOT, "assets/characters/comedy-diet.png")
OUT = os.path.join(ROOT, "content/output/20261208-c04-yoga/stills")
NEG = ("extra people, second person, deformed hands, extra fingers, text, watermark, logo, blurry face, "
       "different hairstyle, grey studio background, cartoon, illustration")

KEEP_PERSON = ("Keep her long straight black hair, plain bare face, light grey zip-up hoodie and matching "
               "light grey sweatpants exactly as image2.")
KEEP_ROOM = ("Keep the room exactly as image1: worn beige sofa with knitted throw, wooden coffee table with a "
             "plate of oranges and a tissue box, wooden shelf with pothos plant and framed family photos, "
             "window with floral curtain, warm afternoon daylight, wooden floor. She is inside that room, "
             "not a grey studio backdrop. No other person in frame.")
TAIL = " Cinematic film still, shallow depth of field, vertical composition."

p1 = ("Medium-full shot from head to knees of the young Chinese woman from image2 lying back along the "
      "beige sofa of the living room from image1, shoulders against the armrest, a pale grey knitted "
      "throw blanket pulled up over her chest and legs, her right hand holding a crinkled potato chip bag "
      "resting on the blanket over her stomach, her left hand dangling off the edge of the sofa, a black "
      "smartphone lying face-up on the wooden coffee table in the foreground, her face relaxed and "
      "content looking up at the ceiling, lazy weekend afternoon. " + KEEP_PERSON + " " + KEEP_ROOM + TAIL)

p2 = ("Medium-full shot of the young Chinese woman from image2 sitting cross-legged in the middle of the "
      "beige sofa of the living room from image1, back perfectly straight, palms pressed together in "
      "front of her chest in a yoga prayer pose, eyes closed, calm serene expression, the pale grey "
      "knitted throw blanket folded on the cushion beside her, a black smartphone lying on the wooden "
      "coffee table in the foreground with its screen lit a cool blue-white, that cool screen light "
      "washing over the side of her face. " + KEEP_PERSON + " " + KEEP_ROOM + TAIL)

p3 = ("Medium close-up of the young Chinese woman from image2 sitting cross-legged on the beige sofa of "
      "the living room from image1, leaning forward with elbows on her knees, holding the black "
      "smartphone in both hands close to her chest, looking down at the screen, eyebrows slightly "
      "raised, lips pressed in a flat unimpressed line, the cool white phone screen glowing on her face, "
      "the pale grey knitted throw blanket folded on the cushion beside her. " + KEEP_PERSON + " " +
      KEEP_ROOM + TAIL)

p4 = ("Medium-full shot of the young Chinese woman from image2 lying back on the beige sofa of the living "
      "room from image1, the pale grey knitted throw blanket back up over her chest, her right hand "
      "holding the crinkled potato chip bag, one chip halfway to her mouth, her left hand reaching down "
      "to turn the black smartphone face-down on the wooden coffee table, eyes half closed, a satisfied "
      "smug look. " + KEEP_PERSON + " " + KEEP_ROOM + TAIL)

JOBS = [
    {"i": 1, "seed": 20261208, "denoise": 0.85, "prompt": p1},
    {"i": 2, "seed": 20261209, "denoise": 0.85, "prompt": p2},
    {"i": 3, "seed": 20261210, "denoise": 0.85, "prompt": p3},
    {"i": 4, "seed": 20261211, "denoise": 0.85, "prompt": p4},
]

for j in JOBS:
    out = os.path.join(OUT, "s%02d.png" % j["i"])
    if os.path.exists(out):
        print("SKIP", out, flush=True)
        continue
    cmd = [sys.executable, os.path.join(ROOT, "scripts/qwen_compose.py"),
           "--scene", SCENE, "--char", CHAR, "--prompt", j["prompt"], "--neg", NEG,
           "--seed", str(j["seed"]), "--denoise", str(j["denoise"]), "--out", out]
    print("== still s%02d start" % j["i"], flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("== still s%02d rc=%d exists=%s" % (j["i"], r.returncode, os.path.exists(out)), flush=True)
    print((r.stdout or "")[-300:], (r.stderr or "")[-300:], flush=True)

print("ALL DONE", flush=True)
