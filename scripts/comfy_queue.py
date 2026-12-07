#!/usr/bin/env python3
"""ComfyUI 队列状态（2026-12-01 开发部规则：排队即提交，不等空闲）。

规则（Owner）：ComfyUI 在跑任务时**不要等**——把要跑的任务直接 POST 到 /prompt，
让它在 ComfyUI 的 task list 里排队即可；等空闲再提交等于白等一整镜的时间。

配套纪律：卡在跑的时候**不要 POST /free**（unload_models 会把正在跑的那条 job 的模型
挤掉，别人的任务被拖慢甚至重载）。free 只在队列空的时候做。

用法：
    from comfy_queue import state, busy
    if busy():        # True = 有任务在跑，或连不上（连不上也不冒险 free）
        ...
"""
import json
import urllib.request

HOST = "http://192.168.178.104:8188"


def state():
    """返回 (running, pending)；连不上返回 None（不能当成空队列）。"""
    try:
        q = json.load(urllib.request.urlopen(f"{HOST}/queue", timeout=8))
        return (len(q.get("queue_running") or []), len(q.get("queue_pending") or []))
    except Exception:
        return None


def busy():
    """有任务在跑 = 不要 /free；连不上也按忙处理。"""
    s = state()
    if s is None:
        return True
    return s[0] > 0


def free_gpu(force=False):
    """清显存（仅在卡空闲时）。返回 ('freed'|'skipped-busy'|'skipped-force-off')。"""
    if not force and busy():
        return "skipped-busy"
    try:
        req = urllib.request.Request(
            HOST + "/free",
            data=json.dumps({"unload_models": True, "free_memory": True}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=15).read()
        return "freed"
    except Exception:
        return "failed"


if __name__ == "__main__":
    print(state())
