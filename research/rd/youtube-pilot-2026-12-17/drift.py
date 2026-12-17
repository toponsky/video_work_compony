#!/usr/bin/env python3
"""段间 F0/音色漂移（与 12-16 口径同法：自相关 F0；26 mel→DCT13 余弦）"""
import sys, json, wave, numpy as np, pathlib
def load(p):
    w=wave.open(str(p)); sr=w.getframerate(); n=w.getnframes(); ch=w.getnchannels(); x=np.frombuffer(w.readframes(n),dtype=np.int16).astype(np.float32)/32768
    if ch>1: x=x.reshape(-1,ch).mean(axis=1)
    if sr!=16000:
        # 简单重采样
        m=int(len(x)*16000/sr); x=np.interp(np.linspace(0,len(x)-1,m),np.arange(len(x)),x)
    return x
def frames(x,win=400,hop=160):
    n=1+(len(x)-win)//hop if len(x)>=win else 0
    return np.stack([x[i*hop:i*hop+win] for i in range(n)]) if n else np.zeros((0,win))
def f0_stats(x):
    fr=frames(x); f0s=[]
    for f in fr:
        f=f-f.mean(); e=(f*f).sum()
        if e<1e-4: continue
        ac=np.correlate(f,f,'full')[len(f)-1:]
        lo,hi=int(16000/400),int(16000/70)
        if hi>=len(ac): continue
        k=lo+int(np.argmax(ac[lo:hi]))
        if ac[k]/ac[0]>0.35: f0s.append(16000/k)
    if not f0s: return (np.nan,np.nan)
    return (float(np.median(f0s)), float(np.std(f0s)))
def mfcc_mean(x):
    f=frames(x)*np.hanning(400); S=np.abs(np.fft.rfft(f,n=512))**2
    mel=np.linspace(0,2595*np.log10(1+8000/700),28); hz=700*(10**(mel/2595)-1); bin_=np.round(hz/16000*512).astype(int)
    M=np.zeros((S.shape[0],27))
    for i in range(27):
        a,b=bin_[i],max(bin_[i+1],bin_[i]+1); M[:,i]=S[:,a:b].mean(axis=1)
    L=np.log(M+1e-8); n=np.arange(27); D=np.cos(np.pi/27*(n+0.5)*np.arange(13)[:,None]); C=L@D.T
    return C.mean(axis=0)
def cos(a,b): return float(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))
if __name__=='__main__':
    files=sorted(pathlib.Path(sys.argv[1]).glob('dh*.wav'))
    meds=[];wst=[];mf=[]
    for p in files:
        x=load(p); m,s=f0_stats(x); meds.append(m); wst.append(s); mf.append(mfcc_mean(x))
    sims=[cos(mf[i],mf[j]) for i in range(len(mf)) for j in range(i+1,len(mf))]
    res={'n':len(meds),'f0_range':round(float(np.nanmax(meds)-np.nanmin(meds)),1),'f0_std':round(float(np.nanstd(meds)),1),'within_std':round(float(np.nanmean(wst)),1),'sim_mean':round(float(np.mean(sims)),3),'sim_min':round(float(np.min(sims)),3)}
    print(json.dumps(res,ensure_ascii=False)); json.dump(res,open(pathlib.Path(sys.argv[1]).parent/'drift.json','w'),ensure_ascii=False,indent=1)
