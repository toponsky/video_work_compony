#!/usr/bin/env python3
"""跨平台发布结果回写中台（2026-12-11 CFO 硬要求）。

做三件事：
  1. 把该条 `company.platforms` 追加平台（去重，不改 status/published_at）
  2. 往 `publish_events` 写一条（成功/失败都写，失败带错误码），/publish 页三平台列才有数
  3. 写本地台账 `state/publish-ledger.json`，key = slug|day|platform（去重 + 判断"发过没"）

用法：
  python3 scripts/record_publish.py --slug X --day 2026-12-11 --platform douyin --status success --title "标题"
  python3 scripts/record_publish.py --slug X --platform xhs --status failed --error "AUTH_FAIL 300342"
"""
import argparse, datetime, json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"
LEDGER = os.path.join(ROOT, "state", "publish-ledger.json")


def _req(method, url, body=None, timeout=15):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method=method)
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read() or b"{}")


def ledger_load():
    try:
        return json.load(open(LEDGER, encoding="utf-8"))
    except Exception:
        return {"items": {}}


def ledger_save(d):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    json.dump(d, open(LEDGER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--platform", required=True, choices=["sph", "channels", "douyin", "xhs"])
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--status", default="success", choices=["success", "failed", "pending"])
    ap.add_argument("--title", default="")
    ap.add_argument("--error", default="")
    ap.add_argument("--url", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    plat = "channels" if a.platform == "sph" else a.platform
    key = f"{a.slug}|{a.day}|{plat}"

    led = ledger_load()
    prev = led["items"].get(key)
    # 去重：同 slug+day+platform 已成功就不再重复写（失败重试允许覆盖成 success）
    if prev and prev.get("status") == "success" and a.status == "success":
        print(f"SKIP_DUP {key}")
        return 0

    if not a.dry:
        # 1) company.platforms 追加（去重）——**仅成功时追加**
        # 2026-12-31 修：旧版 failed 也追加平台 → Pi 出现 status=published_partial 但 platforms 含 sph
        # （猫补发失败后 Pi=['douyin','xhs','sph']）→ verify 误判 ALL_OK 而 queue/ledger 仍 partial。
        if a.status == "success":
            try:
                data = _req("GET", f"{PI}/api/company")
                row = next((i for i in data.get("items", []) if i.get("slug") == a.slug), None)
                if row:
                    plats = row.get("platforms") or []
                    if isinstance(plats, str):
                        try:
                            plats = json.loads(plats)
                        except Exception:
                            plats = []
                    cplat = "sph" if plat == "channels" else plat   # company.platforms 用 sph 表示视频号
                    if cplat not in plats:
                        plats.append(cplat)
                        _req("PATCH", f"{PI}/api/company/{a.slug}", {"platforms": plats})
                        print(f"PLATFORMS {a.slug} -> {plats}")
                    else:
                        print(f"PLATFORMS {a.slug} 已含 {plat}")
                else:
                    print(f"WARN 中台没有条目 {a.slug}，只记 publish_events")
            except Exception as e:
                print("WARN patch platforms 失败:", str(e)[:120])
        else:
            print(f"SKIP_PLATFORMS {plat} {a.status}（失败不追加平台；只记 event/ledger）")

        # 2) publish_events（/publish 页读这个）
        try:
            body = {"slug": a.slug, "day": a.day, "platform": plat, "status": a.status,
                    "title": a.title, "error": a.error or None, "url": a.url or None,
                    "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
            _req("POST", f"{PI}/api/publish-events", body)
            print(f"EVENT {plat} {a.slug} {a.status}")
        except Exception as e:
            print("WARN publish-events 失败:", str(e)[:120])

    # 3) 统一写发布流水（publish-channels.log），三平台都留痕
    try:
        with open(os.path.join(ROOT, "state", "publish-channels.log"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} {a.slug} {plat} {a.status}"
                    + (f" {a.error[:80]}" if a.error else "") + "\n")
    except Exception:
        pass

    # 4) 本地台账
    led["items"][key] = {"slug": a.slug, "day": a.day, "platform": plat, "status": a.status,
                         "error": a.error, "at": datetime.datetime.now().isoformat(timespec="seconds")}
    ledger_save(led)
    print(f"LEDGER {key} = {a.status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
