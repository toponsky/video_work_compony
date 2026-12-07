#!/usr/bin/env python3
"""27B（llama.cpp）本地审片：视频/图片 → 严格结论。
用法：python3 scripts/review27.py --video a.mp4 [--mode video|images] [--max-frames 30]
"""
import argparse, json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, uuid

HOST="http://192.168.178.104:8188"
MODEL="Qwen3.5\\Qwen3.5-27B-Q6_K.gguf"
MMPROJ="Qwen3.5\\mmproj-F32.gguf"

SYSTEM=("你是严格的短视频审片员，语气克制，只写观察到的事实，禁止客套和总结性赞美。\n"
 "判定规则：\n"
 "1. 人物一致性——跨镜头是否同一张脸；不同角色必须分开描述（例如年轻女性/老年女性），不得把两个人说成同一个人换衣服。\n"
 "2. 手部与肢体——数手指、看关节方向、有无穿模。\n"
 "3. 多余元素——画面里出现几个人，是否有不该有的物体或人。\n"
 "4. 场景一致——背景是否同一间房；家具位置是否变化。\n"
 "5. 字幕——是否清晰、有无遮挡人脸、有无错字。\n"
 "6. 开场——第一秒是否有人脸和冲突信息。\n"
 "每一条给「通过/不通过 + 第几秒的证据」。最后一行只写：结论：通过 或 结论：不通过，附一句理由。")

CUSTOM=("审核这条 15 秒竖屏短剧。逐条按系统规则判定，指出具体秒数。"
        "如果两个镜头里是不同角色（例如儿媳和婆婆），必须分别说明，不要说成同一人。")

def upload(path, mime="video/mp4"):
    b="----r"+uuid.uuid4().hex; d=open(path,"rb").read(); n=os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{n}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
          +d+b"\r\n"+f"--{b}--\r\n".encode())
    r=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=600))["name"]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--video",required=True)
    ap.add_argument("--mode",default="video"); ap.add_argument("--max-frames",type=int,default=30)
    ap.add_argument("--fps",type=int,default=2); ap.add_argument("--timeout",type=int,default=3600)
    a=ap.parse_args()
    name=upload(a.video); print("uploaded",name,flush=True)
    g={
      "1":{"class_type":"VHS_LoadVideo","inputs":{"video":name,"force_rate":a.fps,"custom_width":0,"custom_height":0,
            "frame_load_cap":a.max_frames,"skip_first_frames":0,"select_every_nth":1,"format":"AnimateDiff"}},
      "2":{"class_type":"llama_cpp_model_loader","inputs":{"model":MODEL,"mmproj":MMPROJ,"chat_handler":"Qwen3.5",
            "n_ctx":8192,"vram_limit":-1,"image_min_tokens":0,"image_max_tokens":0}},
      "3":{"class_type":"llama_cpp_parameters","inputs":{"max_tokens":1200,"top_k":30,"top_p":0.9,"min_p":0.05,
            "typical_p":1,"temperature":0.3,"repeat_penalty":1,"frequency_penalty":0,"present_penalty":0,
            "mirostat_mode":0,"mirostat_eta":0.1,"mirostat_tau":5,"state_uid":-1}},
      "4":{"class_type":"llama_cpp_instruct_adv","inputs":{"llama_model":["2",0],"preset_prompt":"Empty - Nothing",
            "custom_prompt":CUSTOM,"system_prompt":SYSTEM,"inference_mode":a.mode,"max_frames":a.max_frames,
            "max_size":1024,"seed":42,"force_offload":False,"save_states":False,
            "parameters":["3",0],"images":["1",0]}},
      "5":{"class_type":"easy saveText","inputs":{"output_file_path":"","file_name":"","file_extension":"txt",
            "overwrite":True,"text":["4",0]}},
    }
    req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":g,"client_id":"r27"}).encode(),
                               headers={"Content-Type":"application/json"})
    try:
        pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("VALIDATION",e.code,e.read().decode()[:600]); return
    print("submitted",pid,flush=True)
    t0=time.time(); out=None
    while time.time()-t0<a.timeout:
        h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
        if pid in h:
            st=h[pid].get("status",{})
            if st.get("status_str")=="error":
                print("ERROR", json.dumps(st.get("messages",[]),ensure_ascii=False)[:500]); return
            for node in h[pid].get("outputs",{}).values():
                for k,v in node.items():
                    for it in (v if isinstance(v,list) else []):
                        if isinstance(it,dict) and it.get("filename"): out=it
            if out: break
        time.sleep(5)
    if not out: print("TIMEOUT"); return
    q=urllib.parse.urlencode({"filename":out["filename"],"subfolder":out.get("subfolder",""),"type":out.get("type","output")})
    print(urllib.request.urlopen(f"{HOST}/view?{q}",timeout=180).read().decode("utf-8","ignore")[:2000])
    print(f"[{time.time()-t0:.0f}s]")

if __name__=="__main__": main()
