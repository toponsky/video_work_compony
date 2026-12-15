#!/usr/bin/env python3
"""GPU 互斥闸（2026-12-07 Owner 批准方案 A）

背景：32GB 卡装不下 ComfyUI（29GB）+ tela（15GB）同时跑。实测两边并发时 tela 卡死
45 分钟无输出（CPU 时间 30 秒只涨 0.02s），ComfyUI 也会 OOM。

做法：一个锁文件 `state/gpu.lock`，谁出片谁持有；后到的等或退出。
- 死进程自动破锁（pid 不在 / TTL 超时）
- 子进程继承 `GPU_GATE_HELD=1`，不会重复抢（h3_drama4 调 qwen_compose 就是这种嵌套）

CLI：
  python3 scripts/gpu_gate.py acquire --engine comfy --wait 1800
  python3 scripts/gpu_gate.py release
  python3 scripts/gpu_gate.py status
"""
import argparse, atexit, json, os, socket, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = os.path.join(ROOT, "state", "gpu.lock")
DEFAULT_TTL = 3600          # 秒；超过即视为僵死锁
POLL = 10


def _read():
    try:
        return json.load(open(LOCK, encoding="utf-8"))
    except Exception:
        return None


def _alive(pid):
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def status(clean=True):
    """锁状态。2026-12-15 主管：**pid 已不在 → 自动清锁**（重启后陈旧锁会挡 20:00 预备段）。"""
    d = _read()
    if not d:
        return {"held": False}
    age = time.time() - float(d.get("ts", 0))
    alive = _alive(d.get("pid"))
    stale = (not alive) or age > float(d.get("ttl", DEFAULT_TTL))
    if clean and not alive:
        try:
            os.remove(LOCK)
        except OSError:
            pass
        try:
            with open(os.path.join(ROOT, "state", "gpu-lock-clean.log"), "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} auto-clean dead-pid lock "
                        f"engine={d.get('engine')} pid={d.get('pid')} age={round(age)}s\n")
        except Exception:
            pass
        return {"held": False, "cleaned": True, "engine": d.get("engine"), "pid": d.get("pid")}
    return {"held": True, "engine": d.get("engine"), "pid": d.get("pid"),
            "host": d.get("host"), "age_s": round(age), "alive": alive, "stale": stale}


def acquire(engine, wait=1800, ttl=DEFAULT_TTL):
    """抢锁。返回 True=拿到。嵌套调用（GPU_GATE_HELD=1）直接放行。"""
    if os.environ.get("GPU_GATE_HELD") == "1":
        # 只有「锁的持有者仍是本进程树的根」才放行；父进程死了的孤儿必须重新排队，
        # 否则孤儿带着 GPU_GATE_HELD=1 会绕过互斥（2026-12-07 实际发生过）。
        d = _read()
        owner = os.environ.get("GPU_GATE_OWNER")
        if d and owner and str(d.get("pid")) == str(owner) and _alive(d.get("pid")):
            return True
        os.environ.pop("GPU_GATE_HELD", None)
        os.environ.pop("GPU_GATE_OWNER", None)
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    t0 = time.time()
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            payload = {"engine": engine, "pid": os.getpid(), "host": socket.gethostname(),
                       "ts": time.time(), "ttl": ttl,
                       "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
            os.write(fd, json.dumps(payload).encode())
            os.close(fd)
            os.environ["GPU_GATE_HELD"] = "1"
            os.environ["GPU_GATE_OWNER"] = str(os.getpid())
            atexit.register(release)
            print(f"[gpu] 拿到锁：{engine} pid={os.getpid()}", flush=True)
            return True
        except FileExistsError:
            s = status()
            if s.get("stale"):
                print(f"[gpu] 破僵死锁（{s.get('engine')} pid={s.get('pid')} "
                      f"age={s.get('age_s')}s alive={s.get('alive')}）", flush=True)
                try:
                    os.remove(LOCK)
                except OSError:
                    pass
                continue
            if time.time() - t0 >= wait:
                print(f"[gpu] 等待超时：{s.get('engine')} 正持有锁 "
                      f"（pid={s.get('pid')} age={s.get('age_s')}s），放弃", flush=True)
                return False
            print(f"[gpu] {s.get('engine')} 正在用卡（age={s.get('age_s')}s），等待…", flush=True)
            time.sleep(POLL)


def release():
    d = _read()
    if d and int(d.get("pid", -1)) == os.getpid():
        try:
            os.remove(LOCK)
            print(f"[gpu] 释放锁（{d.get('engine')}）", flush=True)
        except OSError:
            pass
        os.environ.pop("GPU_GATE_HELD", None)
        os.environ.pop("GPU_GATE_OWNER", None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["acquire", "release", "status"])
    ap.add_argument("--engine", default="comfy", choices=["comfy", "tela"])
    ap.add_argument("--wait", type=int, default=1800)
    ap.add_argument("--ttl", type=int, default=DEFAULT_TTL)
    a = ap.parse_args()
    if a.cmd == "acquire":
        sys.exit(0 if acquire(a.engine, a.wait, a.ttl) else 9)
    if a.cmd == "release":
        release()
        return
    print(json.dumps(status(), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
