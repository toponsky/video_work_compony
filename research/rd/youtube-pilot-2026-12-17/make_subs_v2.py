#!/usr/bin/env python3
"""字幕 v2（2026-12-16 审查部打回整改）：
- 不拆词/数字/ASCII/英文名；禁孤立标点；单屏 ≤2 行（≤3 行仅在无解时）；长句拆多条限时 event
- 字幕只落底部安全区（MarginV 190，字 48，2 行 ≈ 1606–1730）；卡片内容 ≤1440 不压图
- 可选：标题卡 hook 人声字幕（--hook1/--hook2 wav）
用法：python3 make_subs_v2.py <spec.json> <out.ass> [--hook1 wav --hook2 wav]
"""
import json, re, sys, subprocess, argparse

CJK_W=1.0; ASC_W=0.52; LINE_W=15.0; MAXLINES=2; FONT=48; MARGINV=190

def is_ascii_alnum(c): return c.isascii() and c.isalnum()
CNUM='零一二两三四五六七八九十百千万亿点'
UNIT='万亿兆元美元年月日天号小时分钟秒次个条张块只件箱盒瓶斤公斤米厘米克度成倍岁家部名额句段页层位名人帧词步'
def _bundle_num(text, i):
    """从 i 起，把 数字/CJK数字 + 后续数字/单位 绑成一个 atom（不拆「六百六十五万」「2.21亿」「2025年」）"""
    j=i
    while j<len(text) and (text[j] in CNUM or text[j] in UNIT or text[j].isdigit()):
        if text[j] in UNIT and j>i:
            j+=1
            # 单位后可再跟一个单位（美元/小时/分钟/公斤/厘米）
            if text[j:j+2] in ('美元','小时','分钟','公斤','厘米','毫米'):
                j+=2
            elif j<len(text) and text[j] in '元时钟斤米尺': j+=1
            if text[j:j+2] in ('美元','小时','分钟','公斤','厘米','毫米'):
                j+=2
            break
        j+=1
    return j

def atoms(text):
    i=0; out=[]; n=len(text)
    while i<n:
        c=text[i]
        if c==' ':
            i+=1; continue
        if is_ascii_alnum(c) or (c in '.$,%-+/_:×' and out and any(ch.isdigit() for ch in out[-1])):
            j=i
            while j<n and (is_ascii_alnum(text[j]) or text[j] in '.$,%-+/_:×'):
                j+=1
            # 数字后接 CJK 单位/数词，绑一起（2.21亿 / 2025年 / 561秒）
            if any(ch.isdigit() for ch in text[i:j]):
                k=_bundle_num(text,j)
                if k>j: j=k
            out.append(('A',text[i:j])); i=j
        elif c in CNUM:
            j=_bundle_num(text,i)
            out.append(('A',text[i:j])); i=j
        elif c in '，。；：？！、,.;:?!':
            out.append(('P',c)); i+=1
        else:
            out.append(('C',c)); i+=1
    return out

def disp_w(s):
    w=0.0
    for ch in s:
        w += ASC_W if ch.isascii() else CJK_W
    return w

def _is_word(a):
    return a[0]=='A' and any(ch.isascii() and ch.isalpha() for ch in a[1])
def _ends_ascii(a):
    return bool(a[1]) and a[1][-1].isascii() and a[1][-1].isalnum()
def join_atoms(ats):
    out=''; prev=None
    for a in ats:
        kind,s=a
        if prev is not None:
            add=False
            if prev[0]=='A' and kind=='A':
                if _is_word(prev) or _is_word(a):
                    # 词与词/词与数字之间加空格；数字单位与数字单位不加
                    if not (prev[0]=='A' and kind=='A' and not _is_word(prev) and not _is_word(a)):
                        add=True
                if prev[1][-1:] in '年月日号' and kind=='A' and any(ch.isdigit() for ch in s[:1]):
                    add=False
            elif prev[0]=='A' and kind=='C' and _ends_ascii(prev):
                add=True
            elif prev[0]=='C' and kind=='A' and _is_word(a):
                add=True
            if add and out and not out.endswith(' '): out+=' '
        out+=s; prev=a
    return out

def wrap_clause(cl, maxw=LINE_W):
    """cl: list of (kind,s) atoms of one clause（含末尾标点）。返回 lines（不拆 atom，不孤立标点）"""
    lines=[]; cur=[]; curw=0.0
    for a in cl:
        kind,s=a
        w=disp_w(s) + (0 if (not cur or (cur[-1][0]=='A' and kind=='A')) else 0)
        if kind=='A' and cur and cur[-1][0]=='A': w+=0.5
        if cur and curw + w > maxw:
            # 标点不能起行：若该 atom 是标点，留在当前行
            if kind=='P':
                cur.append(a); curw+=w
                lines.append(join_atoms(cur)); cur=[]; curw=0.0
                continue
            # 换行前：若当前行末尾是标点且行内容仅标点？不加；直接换
            lines.append(join_atoms(cur)); cur=[]; curw=0.0
        cur.append(a); curw += w
    if cur: lines.append(join_atoms(cur))
    # 清理：行首标点并入上一行；单行过宽（超 maxw+2）时按 atom 再切（保守：不切 atom，允许略宽）
    fixed=[]
    for ln in lines:
        if fixed and ln and ln[0] in '，。；：？！、,.;:?!':
            fixed[-1]+=ln
        else:
            fixed.append(ln)
    return fixed

def split_clauses(text):
    ats=atoms(text); clauses=[]; cur=[]
    for a in ats:
        cur.append(a)
        if a[0]=='P' and a[1] in '，。；：？！、,.;:?!':
            clauses.append(cur); cur=[]
    if cur: clauses.append(cur)
    return [c for c in clauses if c]

def make_screens(text, maxlines=MAXLINES):
    clauses=split_clauses(text); screens=[]; cur=[]
    for cl in clauses:
        ls=wrap_clause(cl)
        if len(ls)==1 and cur and len(cur)+1<=maxlines:
            cur=cur+ls
        elif len(ls)==1 and not cur:
            cur=ls
        elif len(ls)<=maxlines and not cur:
            cur=ls
        else:
            if cur: screens.append(cur); cur=[]
            if len(ls)<=maxlines:
                cur=ls
            else:
                for k in range(0,len(ls),maxlines):
                    chunk=ls[k:k+maxlines]
                    if len(chunk)<maxlines and k+maxlines>=len(ls): cur=chunk
                    else: screens.append(chunk)
    if cur: screens.append(cur)
    # 若某屏只有 1 行且与下一屏首行可合并且总宽≤LINE_W*2，尝试合并（保证不超 2 行）
    merged=[]
    for sc in screens:
        if merged and len(merged[-1])+len(sc)<=maxlines and sum(disp_w(x) for x in merged[-1]+sc)<=LINE_W*maxlines*0.95:
            merged[-1]=merged[-1]+sc
        else:
            merged.append(sc)
    return merged

def ts(t):
    h=int(t//3600); m=int((t%3600)//60); s=t%60
    return f"{h}:{m:02d}:{s:05.2f}"

def events_for_shot(sh, text=None, t0=None, t1=None, maxlines=MAXLINES):
    text=(text if text is not None else (sh.get('line') or '')).strip()
    if not text: return []
    # 去掉 CJK 与数字/英文之间的空格（"2025 年 12 月"→"2025年12月"、"tela 负责"→"tela负责"），ASCII 词间空格保留（Seed Audio）
    text=re.sub(r'\s+(?=[\u4e00-\u9fff])', '', text)
    text=re.sub(r'(?<=[\u4e00-\u9fff])\s+', '', text)
    t0=sh['start'] if t0 is None else t0; t1=sh['end'] if t1 is None else t1
    screens=make_screens(text, maxlines)
    if not screens: return []
    weights=[max(disp_w(''.join(sc)),1.0) for sc in screens]
    total=sum(weights)
    a=t0+0.10; b=t1-0.10
    if b-a < 0.6*len(screens): b=a+0.6*len(screens)
    ev=[]; t=a
    for i,(sc,w) in enumerate(zip(screens,weights)):
        d=(b-a)*w/total
        if i==len(screens)-1: e=b
        else: e=t+d
        ev.append((t,e,'\\N'.join(sc)))
        t=e
    return ev

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('out'); ap.add_argument('--hook1'); ap.add_argument('--hook2'); ap.add_argument('--hook-text1',default='没有真人的频道，能赚到钱吗？'); ap.add_argument('--hook-text2',default='先看这五个。')
    a=ap.parse_args()
    s=json.load(open(a.spec,encoding='utf-8'))
    def dur(p):
        return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip())
    events=[]
    s0=s['shots'][0]
    h1=(s0.get('hook_text1') or a.hook_text1); h2=(s0.get('hook_text2') or a.hook_text2)
    # 标题卡 hook
    if a.hook1 and a.hook2:
        d1=dur(a.hook1); d2=dur(a.hook2)
        t=0.70; t1=t+d1
        events += events_for_shot(s0, h1, t, min(t1,7.6))
        t2=t1+0.35; t3=min(t2+d2,7.75)
        events += events_for_shot(s0, h2, t2, t3)
    for sh in s['shots']:
        if sh is s0: continue
        ev=events_for_shot(sh)
        events += ev
    # 排序 + 去重叠（同一时间只留一个：按开始时间）
    events.sort(key=lambda x:x[0])
    fixed=[]
    for e in events:
        st,en,tx=e
        if fixed and st < fixed[-1][1]-0.01:
            # 与上一事件重叠：缩短上一事件
            ps,pe,pt=fixed[-1]
            fixed[-1]=(ps, max(ps+0.5, min(pe, st-0.02)), pt)
        fixed.append((st,en,tx))
    head="""
[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,STHeiti,48,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,60,60,190,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""[1:]
    out=[head]
    for st,en,tx in fixed:
        out.append(f"Dialogue: 0,{ts(st)},{ts(en)},Default,,0,0,0,,{tx}")
    open(a.out,'w',encoding='utf-8').write('\n'.join(out)+'\n')
    print('SUBS_V2',len(fixed),'events;',sum(1 for _ in fixed),'screens')
if __name__=='__main__': main()
