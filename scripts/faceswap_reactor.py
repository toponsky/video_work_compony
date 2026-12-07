#!/usr/bin/env python3
"""ReActor 换脸：把 source 的脸换到 target 上。用法：python3 faceswap.py source.png target.png out.png"""
import json, os, sys, time, urllib.request, urllib.parse, uuid
HOST="http://192.168.178.104:8188"
def up(path):
    b="----fs"+uuid.uuid4().hex; name=uuid.uuid4().hex[:8]+"_"+os.path.basename(path)
    body=(f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
          +f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: image/png\r\n\r\n".encode()
          +open(path,"rb").read()+b"\r\n"+f"--{b}--\r\n".encode())
    req=urllib.request.Request(HOST+"/upload/image",data=body,headers={"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(req,timeout=300))["name"]
src,tgt,out=sys.argv[1],sys.argv[2],sys.argv[3]
s=up(src); t=up(tgt)
g={"1":{"class_type":"LoadImage","inputs":{"image":t}},
   "2":{"class_type":"LoadImage","inputs":{"image":s}},
   "3":{"class_type":"ReActorFaceSwap","inputs":{"enabled":True,"input_image":["1",0],"source_image":["2",0],
        "swap_model":"inswapper_128.onnx","facedetection":"retinaface_resnet50",
        "face_restore_model":"codeformer-v0.1.0.pth","face_restore_visibility":1.0,"codeformer_weight":0.6,
        "detect_gender_input":"no","detect_gender_source":"no","input_faces_index":"0","source_faces_index":"0","console_log_level":1}},
   "4":{"class_type":"SaveImage","inputs":{"images":["3",0],"filename_prefix":"dsh/swap"}}}
req=urllib.request.Request(HOST+"/prompt",data=json.dumps({"prompt":g,"client_id":uuid.uuid4().hex}).encode(),headers={"Content-Type":"application/json"})
pid=json.load(urllib.request.urlopen(req,timeout=60))["prompt_id"]; print("submitted",pid,flush=True)
t0=time.time(); outinfo=None
while time.time()-t0<900:
    h=json.load(urllib.request.urlopen(f"{HOST}/history/{pid}",timeout=30))
    if pid in h:
        st=h[pid].get("status",{})
        if st.get("status_str")=="error": print("ERROR",json.dumps(st.get("messages",[]),ensure_ascii=False)[:500]); sys.exit(1)
        for node in h[pid].get("outputs",{}).values():
            for v in node.values():
                for it in (v if isinstance(v,list) else []):
                    if isinstance(it,dict) and it.get("filename"): outinfo=it
        if outinfo: break
    time.sleep(2)
if not outinfo: print("TIMEOUT"); sys.exit(1)
q=urllib.parse.urlencode({"filename":outinfo["filename"],"subfolder":outinfo.get("subfolder",""),"type":outinfo.get("type","output")})
open(out,"wb").write(urllib.request.urlopen(f"{HOST}/view?{q}",timeout=300).read())
print("saved",out,f"{time.time()-t0:.0f}s")


# --- GPU 互斥闸（2026-12-07 Owner 批方案 A）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate as _gg
    _gg.acquire('comfy')
except SystemExit:
    raise
except Exception:
    pass
