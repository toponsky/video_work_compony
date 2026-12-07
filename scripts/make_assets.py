#!/usr/bin/env python3
"""生成素材库：人物卡 / 场景板 / 道具。用法：python3 scripts/make_assets.py [--only characters|scenes|props]"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comfy_gen import graph, run, download

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = ("photorealistic reference photograph, even soft studio light, plain light grey background, "
         "front-facing, neutral expression, full upper body, sharp focus, realistic skin texture, no text")
NEG = ("cartoon, illustration, anime, 3d render, cgi, plastic skin, deformed face, extra fingers, "
       "text, letters, watermark, logo, oversaturated, heavy makeup, blurry, cropped face")

CAST = {
  "woman": ("Chinese woman, early 30s, oval face, fair skin with visible pores, no makeup, dark brown eyes, "
            "straight thin eyebrows, dark hair pulled back into a low ponytail, slim build, narrow shoulders, "
            "plain white crew-neck t-shirt, black loose trousers, calm tired bearing", 41000001),
  "mother": ("Chinese woman in her 60s, long face, deep nasolabial lines, short grey-streaked black hair, "
             "olive-green short-sleeve polo shirt with two buttons, dark grey trousers, upright stern bearing, "
             "worn hands", 41000002),
}
SCENES = {
  "living-room": ("an ordinary modest Chinese apartment living room, beige walls, a wooden cabinet, "
                  "a window with white curtains on the left, a low sofa, daylight", 42000001),
  "hallway": ("a narrow apartment hallway seen from the living room, a wooden door frame, dim warm light", 42000002),
  "kitchen": ("a small older Chinese apartment kitchen, white tile wall, wooden cabinets, a kettle on the counter, daylight from a small window", 42000003),
  "doorway": ("the entrance area of a modest Chinese apartment, a wooden front door half open, a shoe rack, warm afternoon light", 42000004),
}
PROPS = {
  "cat-bed": ("an empty round cat bed with a grey cushion on a wooden floor, soft daylight, product shot", 43000001),
}

def gen(prompt, dest, seed, style=STYLE):
    g = graph(prompt + ", " + style, NEG, seed, "asset-" + os.path.basename(dest).split(".")[0], 1080, 1920)
    outs = run(g, timeout=900)
    download(outs[0], dest)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=None)
    a = ap.parse_args()
    man_path = os.path.join(ROOT, "assets", "manifest.json")
    man = json.load(open(man_path, encoding="utf-8"))
    if a.only in (None, "characters"):
        for k, (desc, seed) in CAST.items():
            dest = os.path.join(ROOT, "assets", "characters", f"{k}.png")
            if not os.path.exists(dest): gen(desc, dest, seed); print("char", k)
            if not any(c["id"] == k for c in man["characters"]):
                man["characters"].append({"id": k, "file": f"assets/characters/{k}.png", "attributes": desc})
    if a.only in (None, "scenes"):
        for k, (desc, seed) in SCENES.items():
            dest = os.path.join(ROOT, "assets", "scenes", f"{k}.png")
            if not os.path.exists(dest): gen(desc, dest, seed); print("scene", k)
            if not any(s["id"] == k for s in man["scenes"]):
                man["scenes"].append({"id": k, "file": f"assets/scenes/{k}.png", "description": desc})
    if a.only in (None, "props"):
        for k, (desc, seed) in PROPS.items():
            dest = os.path.join(ROOT, "assets", "props", f"{k}.png")
            if not os.path.exists(dest): gen(desc, dest, seed); print("prop", k)
            if not any(p["id"] == k for p in man["props"]):
                man["props"].append({"id": k, "file": f"assets/props/{k}.png", "description": desc})
    json.dump(man, open(man_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("manifest updated")

if __name__ == "__main__":
    main()
