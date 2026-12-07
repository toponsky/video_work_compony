#!/usr/bin/env python3
"""Seed Audio（字节音频创作模型）——用来给新角色"设计"音色，不替代 IndexTTS。
设计与克隆两条路：
  --design "45岁男性，低沉，略疲惫，语速偏快"      → 用文字描述造一个新音色（无需录音）
  --clone  ref.wav                                → 用几秒参考音克隆
  --text "台词"                                   → 要合成的文本
  --out out.wav

凭据（任选其一，放 ~/.dsh/.credentials.yaml 的 refs）：
  SEED_AUDIO_API_KEY   BytePlus 侧
  VOLC_SPEECH_APPID + VOLC_SPEECH_TOKEN   火山语音侧（豆包语音/声音复刻）

未配置凭据时脚本会明确报错，不静默失败。
"""
import argparse, os, sys

def creds():
    p=os.path.expanduser("~/.dsh/.credentials.yaml")
    d={}
    if os.path.exists(p):
        try:
            import yaml
            d=(yaml.safe_load(open(p)) or {}).get("refs") or {}
        except Exception: pass
    return d

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--design"); ap.add_argument("--clone"); ap.add_argument("--text",required=True)
    ap.add_argument("--out",required=True); a=ap.parse_args()
    c=creds()
    key=c.get("SEED_AUDIO_API_KEY") or os.environ.get("SEED_AUDIO_API_KEY")
    if not key:
        print("缺少 SEED_AUDIO_API_KEY（BytePlus）或 VOLC_SPEECH_APPID/TOKEN（火山语音）。")
        print("拿到后在 ~/.dsh/.credentials.yaml 的 refs 里加一行即可，全公司可用。")
        sys.exit(2)
    # TODO: 拿到正式端点与参数后在此实现；先留清晰出口，避免"假装跑通"
    print("凭据已就绪，但端点/参数尚未接入（等 Owner 确认用 BytePlus 还是火山语音侧）")
    sys.exit(3)

if __name__=="__main__": main()
