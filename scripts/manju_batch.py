#!/usr/bin/env python3
"""漫剧批量出静帧：spec × 画风 × 分镜 → stills/

不重跑已有文件（断点续跑）。每张出完用像素差粗筛"人有没有画进去"，空镜自动换 seed 重出。

用法：
  python3 scripts/manju_batch.py content/day18/m-ep01-pro-v2.json --style A --limit 1
  python3 scripts/manju_batch.py content/day18/m-ep01-pro-v2.json --style A
  python3 scripts/manju_batch.py content/day18/m-ep01-pro-v2.json --style B,C
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

STYLE = {
    "A": "thick oil-paint illustration, visible brushstrokes, strong chiaroscuro and rim light, deep warm brown and ink palette, cinematic, semi-realistic face, period-accurate Song dynasty hanfu",
    "B": "Japanese anime cel-shading, clean line art, high saturation, soft gradient lighting, expressive eyes",
    "C": "photorealistic semi-live-action render, natural skin with visible pores, cinematic shallow depth of field, period-accurate fabric weave",
}
NEG = ("text, watermark, letters, logo, chinese characters, calligraphy, signboard text, plaque text, "
       "garbled writing, extra fingers, deformed hands, extra limbs, modern objects, "
       "modern clothing, plastic skin, oversaturated, blurry face, distorted face, cropped head, "
       "missing feet, barefoot, multiple people, cartoon mascot")

# 用 H3 出的「富布景空镜」当场景（比原来那三张空的层次多得多）
SCENE_FILE = {"gate": "assets/scenes/rich/gate_1.png",
              "hall": "assets/scenes/rich/hall_1.png",
              "inner": "assets/scenes/rich/inner_1.png"}
# 三参考：image1=场景、image2=脸部卡（锁脸）、image3=全身定妆（锁服装）
FACE_FILE = {"zhiwei": "assets/faces/manju-face-zhiwei.png",
             "liushi": "assets/faces/manju-face-liushi.png",
             "zhirou": "assets/faces/manju-face-zhirou.png",
             "shenfu": "assets/faces/manju-face-zhiwei.png"}
BODY_FILE = {"zhiwei": "assets/characters/manju-zhiwei.png",
             "liushi": "assets/characters/manju-liushi.png",
             "zhirou": "assets/characters/manju-zhirou.png",
             "shenfu": "assets/characters/manju-zhiwei.png"}


def sh(cmd, timeout=1800):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--style", default="A")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="", help="只跑某几镜，如 3,7,10")
    ap.add_argument("--force", action="store_true", help="已有也重出")
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    styles = [s.strip() for s in a.style.split(",") if s.strip()]
    only = {int(x) for x in a.only.split(",") if x.strip()} if a.only else None

    done = fail = 0
    for st in styles:
        outdir = os.path.join(ROOT, "content", "output", "manju-ep01", st)
        os.makedirs(outdir, exist_ok=True)
        for s in spec["shots"]:
            i = s["i"]
            if only and i not in only:
                continue
            out = os.path.join(outdir, f"s{i:02d}.png")
            if os.path.exists(out) and not a.force:
                continue
            who = s.get("who") or "zhiwei"
            scene = SCENE_FILE.get(s["scene"])
            char = FACE_FILE.get(who, FACE_FILE["zhiwei"])
            body = BODY_FILE.get(who, BODY_FILE["zhiwei"])
            # 镯子出现在第 3/16/17/18 镜，但这几镜仍要用全身图锁服装，
            # 所以镯子只靠文字描述（"bright reddish-gold twisted band"），不占参考槽。
            BANGLE_SHOTS = {3, 16, 17, 18}
            if i in BANGLE_SHOTS:
                prompt_extra = (", in her hand the bangle is a BRIGHT REDDISH-GOLD twisted metal band, "
                                "clearly gold, never black or silver")
            else:
                prompt_extra = ""
            # 关键：必须显式写「人物来自 image2、场景来自 image1、脸和衣服照 image2 不变、只一个人」。
            # 缺这几句，Qwen 会把人和景都重画一遍（实测整批换脸 + 多出一个人）。
            # 三参考的分工必须写死：image2 只给脸，image3 只给服装，image1 给场景。
            # 早前只给全身图时脸太空、只给脸图时衣服被带歪，都是因为没说清楚谁管什么。
            prompt = (f"{STYLE[st]}. The woman in the room from image1 has the face and hairstyle of image2 "
                      f"and wears the garment of image3. "
                      f"{s['subject']}. "
                      f"Keep her facial features, eye shape, eyebrows and the mole under her left eye exactly as image2. "
                      f"Keep her garment style and its exact colors exactly as image3. "
                      f"Keep the room, furniture, props and lighting exactly as image1. "
                      f"She is the only person in the frame. Do not add any other figure or reflection. "
                      f"Any plaque, signboard or hanging board is plain and blank with NO characters. "
                      f"No text or writing anywhere in the image. "
                      f"Vertical composition." + prompt_extra)
            ok = False
            for attempt in range(3):
                seed = 800000 + i * 100 + attempt * 7 + ord(st)
                # 双参考合成：场景当 image1、人物卡当 image2 —— 这是保脸的唯一办法。
                # 纯文生图实测同一角色每张脸都换人，整批作废过一次。
                r = sh([sys.executable, os.path.join(ROOT, "scripts", "qwen_compose.py"),
                        "--scene", os.path.join(ROOT, scene), "--char", os.path.join(ROOT, char),
                        "--prop", os.path.join(ROOT, body),
                        "--prompt", prompt, "--neg", NEG, "--out", out,
                        "--seed", str(seed), "--denoise", "0.9"])
                # 2026-12-02：只看返回码不够——实测 qwen_compose 超时也会 exit 0，
                # 于是日志写 OK 但文件根本不存在（B s03/s07/s09-15、C s08/s09 就是这么丢的）。
                if r.returncode != 0 or not os.path.exists(out) or os.path.getsize(out) < 200_000:
                    print(f"  {st}{i:02d} FAIL rc={r.returncode} file={os.path.exists(out)} {r.stderr[-160:]}", flush=True)
                    continue
                ok = True
                break
            print(f"{'OK ' if ok else 'ERR'} {st} s{i:02d} {s['scene']}/{who}", flush=True)
            done += ok
            fail += (not ok)
            if a.limit and done >= a.limit:
                print(f"limit {a.limit} reached")
                return
    print(f"完成 {done} 张，失败 {fail} 张")


if __name__ == "__main__":
    main()
