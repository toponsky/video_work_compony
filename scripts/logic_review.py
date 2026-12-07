#!/usr/bin/env python3
"""情节合理性审查：成片帧 + 台词文本 → 本地视觉模型按 5 条规则判定。
用法：python3 scripts/logic_review.py --video x.mp4 --spec content/day16/n-b11-drama.json
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
RUBRIC=("你审的是短剧的【情节合理性】。只判下面的规则，不要评价画质和表演。\n"
 "1. 因果：每个动作都有明确触发原因吗？有没有「无缘无故」的动作\n"
 "2. 动机：人物为什么这么做，观众能不能从画面对白推出来\n"
 "3. 信息顺序：有没有观众还没被告知就发生的事（信息断层）\n"
 "4. 台词与画面一致：台词提到的东西/动作，画面里是否真的出现\n"
 "5. 反转成立：结尾的钩子是否由前面的内容支撑，还是硬拗\n"
 "6. 肢体完整性：人物是否缺腿/缺手/下半身融进道具；站在桌后是否看得到腿\n"
 "每条给：通过/不通过 + 第几秒的证据（指出具体台词或动作）。\n"
 "最后两行：\n"
 "第一行：合理性 X/10\n"
 "第二行：缺陷：<数量> 个，明细：...\n"
 "缺陷只统计【画面缺陷】：缺腿/缺手/多指/穿模/多余人物/文字乱码。"
 "叙事或台词问题不要算进缺陷。")

def upload(path, mime="video/mp4"):
    b="----l"+uuid.uuid4().hex; d=open(path,"rb").read(); n=os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=300))["name"]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True); ap.add_argument("--spec")
    ap.add_argument("--model",default="Qwen3-VL-8B-Instruct"); ap.add_argument("--frames",type=int,default=24)
    a=ap.parse_args()
    lines=[]
    if a.spec:
        sp=json.load(open(a.spec,encoding="utf-8"))
        lines=[f"{i+1}. {s.get('line','')}" for i,s in enumerate(sp.get("shots",[]))]
    prompt=RUBRIC+("\n\n本片台词顺序：\n"+"\n".join(lines) if lines else "")
    name=upload(a.video)
    g={"1":{"class_type":"VHS_LoadVideo","inputs":{"video":name,"force_rate":2,"custom_width":0,"custom_height":0,
            "frame_load_cap":a.frames,"skip_first_frames":0,"select_every_nth":1,"format":"AnimateDiff"}},
       "2":{"class_type":"AILab_QwenVL","inputs":{"model_name":a.model,"quantization":"4-bit (VRAM-friendly)",
            "attention_mode":"auto","preset_prompt":"📹 Video Summary","custom_prompt":prompt,
            "max_tokens":700,"keep_model_loaded":True,"seed":42,"video":["1",0]}},
       "3":{"class_type":"PreviewAny","inputs":{"source":["2",0]}}}
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":g,"client_id":"logic"}).encode(),headers={"Content-Type":"application/json"})
    try:
        pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("VALIDATION",e.read().decode()[:400]); return
    t0=time.time()
    while time.time()-t0<1800:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        if pid in h:
            st=h[pid].get("status",{})
            if st.get("status_str")=="error": print("ERROR", str(st.get("messages"))[-300:]); return
            for node in h[pid].get("outputs",{}).values():
                if isinstance(node,dict) and node.get("text"):
                    print(node["text"] if isinstance(node["text"],str) else node["text"][0])
                    print(f"[{time.time()-t0:.0f}s]"); return
        time.sleep(4)
    print("TIMEOUT")

if __name__=="__main__": main()
