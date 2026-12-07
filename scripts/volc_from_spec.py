#!/usr/bin/env python3
"""从我们的 spec 直接生成火山版：把 5 镜台词/动作拼成分镜描述。用法：python3 scripts/volc_from_spec.py --spec content/day17-b1-drama.json --out x.mp4 [--duration 15]"""
import argparse, json, os, subprocess, sys


def _load_key():
    """自动从技能目录的 .env 读取 ARK_API_KEY，免去手动 export。"""
    import os as _os
    if _os.environ.get("ARK_API_KEY"): return _os.environ["ARK_API_KEY"]
    p=_os.path.expanduser("~/.agents/skills/volc-seedance/.env")
    if _os.path.exists(p):
        for line in open(p,encoding="utf-8"):
            line=line.strip()
            if line.startswith("ARK_API_KEY="):
                _os.environ["ARK_API_KEY"]=line.split("=",1)[1]
                return _os.environ["ARK_API_KEY"]
    return None

SPEAKERS = {
    "mother.png": "婆婆（63岁中国女性，灰白短发，橄榄绿翻领Polo，深灰长裤）",
    "woman.png": "儿媳（32岁中国女性，深棕低马尾，白T恤，黑长裤）",
    "boss.png": "主管（45岁中国男性，短发，藏青Polo，深色西裤）",
    "work-woman.png": "小林（28岁中国女性，齐耳短发，白衬衫，深灰西裤）",
    "host-a.png": "主持人（30岁中国女性，中长直发，米色针织开衫，白T，深蓝牛仔裤，白帆布鞋）",
}
SCENES = {
    "living-room-v2": "老式客厅（米色布艺沙发、木茶几上有橘子和纸巾盒、边柜上摆着全家福和绿萝、下午暖光）",
    "doorway-v2": "老式公寓玄关（半开的木门、鞋架、雨伞、帆布包、镜子、旧门垫、暖光）",
    "kitchen-v2": "老式厨房（白瓷砖、木橱柜、切菜板、电饭煲、水壶、蕾丝窗帘）",
    "office-v1": "开放式办公室（白色办公桌、黑色显示器、绿植、玻璃隔断、浅色百叶窗、冷白光）",
    "office-v2": "开放式办公室（白色办公桌、黑色显示器、绿植、玻璃隔断、浅色百叶窗、冷白光）",
    "insight-kitchen": "新式厨房（白色柜体、石英台面、木地板、右侧大窗、水槽与龙头、靠墙的木菜板）",
    "insight-supermarket": "超市乳品冷柜过道（白色冷柜、成排牛奶、价签、地面反光）",
    "insight-fridge": "冰箱内部（白色内壁、上层鸡蛋盒与牛奶瓶、下层玻璃抽屉）",
}

def _speaker(sp):
    c = (sp.get("compose") or {}).get("char", "")
    return SPEAKERS.get(os.path.basename(c), "人物")

def _short(sp):
    return _speaker(sp).split("（", 1)[0]

def _scene(sp):
    c = (sp.get("compose") or {}).get("scene", "")
    return SCENES.get(os.path.basename(c).replace(".png", ""), "同一间室内房间")

def build_prompt(spec, duration):
    """按 company/16-volc-prompt.md：每段写清谁在说、场景锁死、时间轴之和=请求时长。

    2026-12-03：spec 里显式写了 `volc_prompt` 时直接用它（新线证据镜需要精确的
    运镜/动作/特写时间轴，自动拼装拼不出来）；否则退回自动拼装。
    """
    if spec.get("volc_prompt"):
        return spec["volc_prompt"]
    shots = spec.get("shots", [])
    n = max(1, len(shots))
    scene = _scene(shots[0]) if shots else "同一间室内房间"
    speakers = []
    for sh in shots:
        sp = _speaker(sh)
        if sp not in speakers:
            speakers.append(sp)
    letters = {sp: chr(65 + i) for i, sp in enumerate(speakers)}
    total = float(duration)
    step = total / n
    parts = []
    for i, sh in enumerate(shots):
        s0, s1 = i * step, (i + 1) * step
        who = f"{letters[_speaker(sh)]}（{_short(sh)}）"
        act = sh.get("volc_action") or "面对镜头，动作干脆"
        line = (sh.get("line") or "").strip()
        parts.append(f"{s0:.0f}-{s1:.0f}秒：{who}{act}，用中文说“{line}”。")
    people = "\n".join(f"{chr(65+i)} = {sp}" for i, sp in enumerate(speakers))
    return ("竖屏短剧，写实电影质感，同一房间同一套人物，节奏快，动作干脆，不要慢动作。\n\n"
            f"【场景】全程在同一间{scene}。不要换房间、不要换机位朝向。\n\n"
            f"【人物】\n{people}\n\n"
            "【分镜】\n" + "\n".join(parts) + "\n\n"
            "【声音】现场环境音 + 中文对白；不同角色的音色必须不同（老年女声/年轻女声/中年男声），音量稳定。\n"
            "【禁止】不要字幕、不要水印、不要多余的人、不要换房间。\n")

def _old_build_prompt(sp, duration):
    shots=sp.get("shots",[])
    base=[float(s.get("dur",3)) for s in shots]
    total=sum(base) or duration
    # spec 总时长 < 请求时长时等比拉开时间轴，避免“3 镜 9 秒的描述配 15 秒的片子”
    k=(duration/total) if (duration and total < duration) else 1.0
    t=0.0; parts=[]
    for s,d in zip(shots,base):
        e=t+d*k
        parts.append(f"{t:.0f}-{e:.0f}秒：{s.get('action','')}，用中文说“{s.get('line','')}”。")
        t=e
    return ("竖屏短剧，写实电影质感，同一房间同一套人物，节奏快，动作干脆，不要慢动作。\n"
            + "\n".join(parts)
            + f"\n镜头：手持中景为主，轻微推移。声音：现场环境音 + 中文对白，女声男声分明，音量稳定。")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--spec",required=True); ap.add_argument("--out",required=True)
    ap.add_argument("--duration",type=int,default=15)
    ap.add_argument("--upscale",action="store_true",help="生成后本地超分到 1080x1920")
    ap.add_argument("--resolution",default="480p"); ap.add_argument("--ratio",default="9:16")
    a=ap.parse_args()
    sp=json.load(open(a.spec,encoding="utf-8"))
    pf="/tmp/volc_prompt_"+os.path.basename(a.spec).replace(".json","")+".txt"
    open(pf,"w",encoding="utf-8").write(build_prompt(sp,a.duration))
    print("prompt ->",pf,flush=True)
    key=_load_key()
    if not key: sys.exit("缺少 ARK_API_KEY")
    subprocess.run([sys.executable,"scripts/volc_render.py","--prompt-file",pf,"--out",a.out,
                    "--duration",str(a.duration),"--ratio",a.ratio,"--resolution",a.resolution],check=True)
    if a.upscale and os.path.exists(a.out):
        up=a.out.replace(".mp4","_up.mp4")
        subprocess.run([sys.executable,"scripts/upscale_video.py","--in",a.out,"--out",up,
                        "--w","1080","--h","1920","--fps","24"],check=True)
        print("upscaled ->",up)

if __name__=="__main__": main()
