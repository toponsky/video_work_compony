#!/usr/bin/env python3
"""spec 出片前校验（2026-11-30 新增，规则见 company/10-h3-prompt.md §10–§12）。

检查项：
  1. 每镜 voice 已登记在 assets/manifest.json 的 voices 里（不允许裸路径绕过素材库）
  2. 角色与音色性别/年龄段匹配（男角色不许挂女声样本）
  3. 双人镜（two_shot 或 prop）必须有 compose.prop —— 三参考图
  4. 台词长度估算后，单独成镜会空转（<4.7 秒却占 5 秒）时给出警告
  5. G0 静帧预审没过（still_gate.py 没签）时阻塞：静帧就是 H3 首帧，静帧错=视频必错

用法：python3 scripts/check_spec.py content/day18-w1-work.json
返回码 0 = 通过（可能有警告）；1 = 阻塞（不许开始出片）。
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "assets", "manifest.json")
SPEECH_CHARS_PER_SEC = 0.30   # 中文语速约 0.3 秒/字
MIN_CLIP = 5.0                # H3 单镜下限


def load_manifest():
    m = json.load(open(MANIFEST, encoding="utf-8"))
    voices = {}
    for v in m.get("voices", []):
        voices[v["id"]] = v
        voices[os.path.basename(v.get("file", ""))] = v
        if v.get("file"):
            voices[v["file"]] = v
    chars = {}
    for c in m.get("characters", []):
        chars[c["id"]] = c
        if c.get("file"):
            chars[c["file"]] = c
        chars[os.path.basename(c.get("file", ""))] = c
    return m, voices, chars


def check_take(spec, voices, chars, errors, warns):
    """一镜到底 spec（h3_take.py）：校验 lines 的音色、说话人性别、驱动音轨时长。"""
    take = spec.get("take") or {}
    cls = take.get("chars", [])
    for i, c in enumerate(cls):
        ch = chars.get(c) or chars.get(os.path.basename(c))
        if not ch:
            errors.append(f"chars[{i}] {c} 没在 manifest 登记")
    lines = take.get("lines", [])
    est = 0.15
    for i, ln in enumerate(lines, 1):
        vref = ln.get("voice", "")
        v = voices.get(vref) or voices.get(os.path.basename(vref or ""))
        if not vref:
            errors.append(f"line{i}: 缺 voice")
        elif not v:
            errors.append(f"line{i}: voice「{vref}」没在 manifest 登记")
        sp = ln.get("speaker")
        if sp:
            ch = chars.get(sp) or chars.get(os.path.basename(sp))
            if not ch:
                errors.append(f"line{i}: speaker「{sp}」没在 manifest 登记")
            elif v:
                vsex, csex = (v.get("sex") or "").lower(), (ch.get("sex") or "").lower()
                if vsex and csex and vsex != csex:
                    errors.append(f"line{i}: speaker {ch.get('id')}({csex}) 挂了 {v.get('id')}({vsex}) 的音色")
        est += len(ln.get("line", "")) * SPEECH_CHARS_PER_SEC
        if i < len(lines):
            est += float(ln.get("pause", 0.35))
    if len(lines) > 1 and not take.get("two_shot"):
        warns.append("多句对白但没有 two_shot=true，两张嘴会一起动")
    if est > 14.2:
        errors.append(f"驱动音轨估算 {est:.1f}s，超过 14.2s（H3 上限 15 秒且会补齐帧），剪台词或减停顿")
    elif est < 2.0:
        warns.append(f"驱动音轨估算只有 {est:.1f}s，太短")


def check_feet_gate(spec, errors):
    """G0 静帧预审（2026-12-01）：静帧改了但没重新看脚 → 不许开 H3。

    still_gate.py --dir <outdir>/stills --sign <审查人> 会在 stills/.feet-checked 写戳。
    戳比最新静帧旧 = 静帧换过没复审，阻塞。
    """
    slug = spec.get("slug") or ""
    if not slug:
        return
    outroot = os.path.join(ROOT, "content", "output")
    if not os.path.isdir(outroot):
        return
    for d in sorted(os.listdir(outroot)):
        if not (d == slug or d.startswith(slug + "-v")):
            continue
        stills = os.path.join(outroot, d, "stills")
        if not os.path.isdir(stills):
            continue
        pngs = [os.path.join(stills, f) for f in os.listdir(stills)
                if f.lower().endswith((".png", ".jpg")) and "sheet" not in f]
        if not pngs:
            continue
        newest = max(os.path.getmtime(p) for p in pngs)
        stamp = os.path.join(stills, ".feet-checked")
        if not os.path.exists(stamp):
            errors.append(f"{d}: G0 静帧预审没做 —— 先跑 scripts/still_gate.py --dir content/output/{d}/stills，"
                          "看 still_feet_sheet.png 再过一遍脚，然后 --sign <审查人>")
        elif os.path.getmtime(stamp) < newest:
            errors.append(f"{d}: 静帧比 G0 签核戳新（改过没重新看脚）；重跑 still_gate.py --dir ... --sign <审查人>")


def main():
    if len(sys.argv) < 2:
        sys.exit("用法：python3 scripts/check_spec.py <spec.json>")
    spec_path = sys.argv[1]
    spec = json.load(open(spec_path, encoding="utf-8"))
    # 需求优先闸（2026-12-13 鸣总定，company/32-demand-first.md）
    # spec 必须带 demand.signal + demand.evidence；无证据只能 test_only=true（每周 ≤2 条）
    _dm = spec.get("demand") or {}
    _sig = (_dm.get("signal") or "").strip()
    _evi = (_dm.get("evidence") or "").strip()
    _test = bool(_dm.get("test_only"))
    _DEMAND_ERR = []
    if not _dm:
        _DEMAND_ERR.append("缺 demand 字段：需 {signal, evidence, test_only}（company/32-demand-first.md）")
    else:
        if not _sig:
            _DEMAND_ERR.append("demand.signal 为空：一句话说清这条片回应什么需求")
        if not _test and not _evi:
            _DEMAND_ERR.append("demand.evidence 为空且 test_only=false：无证据必须标 test_only=true（每周 ≤2 条）")
    # 2026-12-14 CFO 裁：test_only 全公司滚动 7 天 ≤2 条（不是每线各 2）
    if _test and not _DEMAND_ERR:
        import datetime as _dt2, glob as _glob, re as _re, os as _os
        def _day_of(sp):
            base = _os.path.basename(sp)
            m = _re.match(r"^(\d{8})-", base) or _re.search(r"(\d{8})", base)
            if not m:
                return None
            try:
                return _dt2.date(int(m.group(1)[:4]), int(m.group(1)[4:6]), int(m.group(1)[6:8]))
            except Exception:
                return None
        _me = _day_of(spec_path)
        if _me:
            _others = []
            for _sp in _glob.glob(_os.path.join(ROOT, "content", "*", "*.json")):
                if _os.path.abspath(_sp) == _os.path.abspath(spec_path):
                    continue
                try:
                    _d = json.load(open(_sp, encoding="utf-8"))
                except Exception:
                    continue
                _dm2 = _d.get("demand") or {}
                if not _dm2.get("test_only"):
                    continue
                # 注：已产的 test_only 同样**计入** 7 天窗口（它确实占用了当周额度）
                # 只有「正在检查的这一条本身已产」才不回溯判 FAIL（见下方 _mydone）
                # 追溯标注（已产未发的历史片）不占本周额度（主管 2026-12-13 裁定）
                if _dm2.get("retroactive") or "追溯标注" in str(_dm2.get("evidence") or "") or "追溯标注" in str(_dm2.get("signal") or ""):
                    continue
                _dd = _day_of(_sp)
                if _dd and abs((_me - _dd).days) <= 6:
                    _others.append((_dd.isoformat(), _os.path.basename(_sp)))
            _myslug = _os.path.splitext(_os.path.basename(spec_path))[0]
            _mydone = _os.path.exists(_os.path.join(ROOT, "content", "output", _myslug, "qc.json"))
            if _dm.get("cfo_override") or _dm.get("override"):
                print(f"TESTONLY_OVERRIDE 已按特批放行：{_dm.get('cfo_override') or _dm.get('override')}")
            elif _mydone:
                print("NOTE test_only 周限：本条已产（qc.json 存在），不按新规回溯判 FAIL")
            elif len(_others) >= 2:
                print("TESTONLY_WEEKLY_CAP 全公司滚动 7 天 test_only 已满 2 条：")
                for _d, _n in sorted(_others):
                    print(f"  - {_d} {_n}")
                print("  → 本条 test_only 需补真实证据，或报 CFO 特批（CFO 2026-12-14 11:02 裁）")
                sys.exit(88)

    if _DEMAND_ERR:
        print("DEMAND_FAIL " + spec_path.split("/")[-1])
        for e in _DEMAND_ERR:
            print("  - " + e)
        sys.exit(88)
    # 2026-12-13 解释型常青（content_class=explainer）：不套 24h/72h，改查复核期
    # 依据：D-20261213 裁定 B'（政策未生效期间长期有效；过期风险靠 review_due 管）
    _cc = str(spec.get("content_class") or "").lower()
    if _cc == "explainer":
        import datetime as _dt
        _due = (spec.get("review_due") or "").strip()
        if not _due:
            # 没写 review_due 但有 review_cycle_days + source_cutoff → 自动推算（更好用，不容易漏）
            _cyc = spec.get("review_cycle_days")
            _cut = str(spec.get("source_cutoff") or "").strip()
            try:
                if _cyc and _cut:
                    _due = (_dt.date.fromisoformat(_cut) + _dt.timedelta(days=int(_cyc))).isoformat()
                    print(f"NOTE review_due 未写，按 source_cutoff+周期推算为 {_due}", flush=True)
            except Exception:
                pass
        if not _due:
            print("EXPLAINER_FAIL 缺 review_due（explainer 类必须写复核到期日）")
            sys.exit(88)
        try:
            _d = _dt.date.fromisoformat(_due)
            if _d < _dt.date.today():
                print(f"EXPLAINER_STALE review_due={_due} 已过期 → 重做或下架")
                sys.exit(88)
        except Exception:
            print(f"EXPLAINER_FAIL review_due 格式不合法：{_due}")
            sys.exit(88)
        if spec.get("source_cutoff") in (None, ""):
            print("EXPLAINER_FAIL 缺 source_cutoff（信息截止日）")
            sys.exit(88)

    _, voices, chars = load_manifest()
    errors, warns = [], []
    _is_music = (spec.get("type") or "") == "music"
    # CTA_SPECIFIC（2026-12-03）：泛泛「关注看下集」勾不起关注，必须写清下集要回答什么
    if not _is_music:
        _cta = spec.get("cta_line") or ""
        _eh = spec.get("end_hook") or ""
        _blobc = _cta or _eh
        if "关注" in _blobc and "下集" in _blobc and "？" not in _blobc and "?" not in _blobc:
            warns.append(f"CTA「{_blobc}」是泛泛承诺，建议改成「下集：<具体悬念>？关注看结果」（11-series 第五节）")


    # 0. 动物舞线（type=dance）：另一套口径，不套喜剧/剧情闸
    #    2026-12-07 新增线《它跳得够妖娆》：拟人动物跳舞，无台词、无口播，音轨复用参考片。
    _typ0 = spec.get("type") or "drama"
    if _typ0 == "dance":
        _errs = []
        _shots = spec.get("shots") or []
        if len(_shots) < 1:
            _errs.append("dance 线至少 1 镜（每镜 5–15 秒）")
        for _i, _s in enumerate(_shots, 1):
            _c = _s.get("compose") or {}
            _scene = _c.get("scene", "")
            _char = _c.get("char", "")
            if "assets/scenes/dance-" not in _scene:
                _errs.append(f"s{_i}: 场景必须是 assets/scenes/dance-*.png（本线独立场景），当前「{_scene}」")
            if "assets/characters/dance-" not in _char:
                _errs.append(f"s{_i}: 人物必须是 assets/characters/dance-*.png（本线独立角色卡），当前「{_char}」")
            if not (_c.get("prompt") or "").strip():
                _errs.append(f"s{_i}: 缺 compose.prompt（首帧）")
            if not (_s.get("end_prompt") or "").strip():
                _errs.append(f"s{_i}: 缺 end_prompt（尾帧）")
            if not (_s.get("action") or "").strip():
                _errs.append(f"s{_i}: 缺 action（动作）")
            _d = float(_s.get("dur") or 0)
            if not (5.0 <= _d <= 15.0):
                _errs.append(f"s{_i}: dur={_d} 越界（dance 线单镜 5–15 秒；要 16–20 秒就拆 2 镜）")
            # 2026-12-08 Owner：表演要妩媚，傻蹦不合格
            _act = (_s.get("action") or "").lower()
            _SEDUCTIVE = ("hip", "body wave", "shoulder", "glance", "lean", "smooth", "shimmy", "sway")
            if _act and not any(w in _act for w in _SEDUCTIVE):
                _errs.append(f"s{_i}: 动作里没有妩媚要素（hip / body wave / shoulder / glance / lean / smooth / shimmy / sway）——"
                             "Owner 2026-12-08：傻蹦乱跳不算妩媚，判不合格")
        if _errs:
            print("阻塞：")
            for _e in _errs:
                print("  -", _e)
            print(f"\nFAIL {os.path.basename(spec_path)}：{len(_errs)} 项阻塞")
            sys.exit(1)
        print(f"PASS {os.path.basename(spec_path)}（{len(_shots)} 镜，dance 线）")
        return

    # 0. 婆媳线闸门（历史：D-20261202-09 停线；2026-12-03 Owner 恢复 D-20261203-05）：
    #    现在**允许**婆媳题材，但只许走婆媳线自己的 spec/资产；
    #    《生活里的小真相》(insight) 仍然不许混入婆媳词（那条线要保持独立）。
    _typ = spec.get("type") or "drama"
    if _typ == "insight":
        _blob = json.dumps(spec, ensure_ascii=False)
        _hits = [w for w in ("婆婆", "儿媳", "婆媳", "娘家", "彩礼") if w in _blob]
        if _hits:
            errors.append(
                f"生活真相线不许混入婆媳词「{'/'.join(_hits)}」——婆媳题材请用 type=drama")

    # 0b. 资产隔离（Owner 2026-12-03 与 2026-12-07 两次强调：**不许跨线复用 assets**）
    #     规则：婆媳线的 6 个旧资产任何线都不许再用；
    #     comedy 线必须用 comedy-* 资产；insight 线必须用 insight-*/host-* 资产。
    OLD_ASSETS = ("assets/characters/woman.png", "assets/characters/mother.png",
                  "assets/scenes/kitchen-v2.png", "assets/scenes/living-room-v2.png",
                  "assets/scenes/doorway-v2.png", "assets/scenes/hallway.png",
                  "assets/characters/comedy-diet.png")
    _t = (spec.get("type") or "drama")
    _blob2 = json.dumps(spec, ensure_ascii=False)
    if _t != "manju":
        _reuse = [a for a in OLD_ASSETS if a in _blob2]
        if _reuse:
            errors.append("资产跨线复用：" + "、".join(_reuse) +
                          "——这条线已删/资产已作废，必须为当前线新建 assets（见 company/03-sop-video.md §8）")
        if _t == "comedy":
            if "assets/characters/comedy-" not in _blob2:
                errors.append("comedy 线必须用 assets/characters/comedy-*.png（新人物卡），不许拿别的线的人卡")
            if "assets/scenes/comedy-" not in _blob2:
                errors.append("comedy 线必须用 assets/scenes/comedy-*.png（新场景卡），不许用 living-room/kitchen 等旧场景")
        if _t == "insight":
            if "assets/scenes/insight-" not in _blob2:
                errors.append("insight 线必须用 assets/scenes/insight-*.png")
            # 2026-12-09 主管：insight 线人物卡接受 host-* 或 insight-*（组规用 insight-* 前缀，闸门不再只认 host-）
            if not ("assets/characters/host-" in _blob2 or "assets/characters/insight-" in _blob2):
                errors.append("insight 线必须用 assets/characters/host-*.png 或 insight-*.png")

    if "take" in spec:
        check_take(spec, voices, chars, errors, warns)
        shots = []
    else:
        shots = spec.get("shots", [])
    if "take" not in spec and not shots:
        if not _is_music:
            errors.append("spec 既没有 shots 也没有 take")

    # 5. 底牌必须说出口（2026-12-01 新增，next-plan 第 2 条）：
    #    reveal_line 是 spec 里写好的「底牌」，它原样出现在某镜台词里，完播才上得去；
    #    没念出来时观众会在接缝处走掉（11-30 w1：底牌没念 → 完播 27.4%，放弃者只看 5.58s）。
    #    6. 关注口播同理（next-plan 第 3 条）：cta_line 必须在某镜被念出来。
    def _norm(t):
        return "".join(ch for ch in (t or "") if ch not in "，。！？；：、,.!?;:\"'“”‘’（）() 　\n\t")

    all_lines = [s.get("line", "") or "" for s in shots] + \
                [ln.get("line", "") or "" for ln in (spec.get("take") or {}).get("lines", [])]
    for key, label in (("reveal_line", "底牌 reveal_line"),):
        want = _norm(spec.get(key))
        if not want:
            warns.append("没有 reveal_line：无法断言「底牌说出口」")
            continue
        if not any(want in _norm(l) for l in all_lines):
            errors.append(f"{label}「{spec.get(key)}」没有出现在任何一镜的 line 里——观众听不到，等于没写")

    # 7. 相邻两镜台词不许相同或互为前缀（拦 11-30 w1 那种「第 3 镜重复第 2 镜还断句」）
    for j in range(len(all_lines) - 1):
        a, b = _norm(all_lines[j]), _norm(all_lines[j + 1])
        if a and b and (a == b or a.startswith(b) or b.startswith(a)):
            errors.append(f"s{j+1}/s{j+2} 相邻两镜台词相同或互为前缀：「{all_lines[j]}」/「{all_lines[j+1]}」")

    # 8. 首镜必须「主角正面 + 当面质问」（2026-12-01 复盘 / next-plan 第 1 条）
    #    证据：两条爆款首镜都是「儿媳正面 + 一句当面质问 + 手上一个具体物」，
    #    3 秒 69.7 / 71.0；我们三条首镜是「对方独白施压」，3 秒 53.1–53.9。
    LEAD_CHARS = {"woman", "work-woman", "manju-face-zhiwei", "manju-zhiwei", "host-a", "comedy-diet", "comedy-lead", "drama-horseman", "comedy-village-man", "comedy-village-man-front", "comedy-village-man-threeq", "comedy-brickworker-man", "comedy-brickworker-man-front", "comedy-brickworker-man-threeq", "comedy-brickworker-woman-front", "comedy-brickworker-woman-threeq", "comedy-shopkeeper-D1", "comedy-shopkeeper-D1-front", "comedy-returner-D1", "comedy-returner-D1-front"}  # 2026-12-08 增补：崖边谐音梗线的男主就是主角  # 2026-12-02 增补漫剧女主卡；2026-12-03 增补新线主持人 host-a；2026-12-07 增补搞笑线女主 comedy-diet
    # 2026-12-09 修：主角质问/反问 hook 这两条是「反转喜剧」的口径，不适用于 insight/dance 等生活线
    _ask_genre = str(spec.get("type") or "").lower() not in ("insight", "dance", "mv", "remake")  # 2026-12-20：翻拍线不套 comedy hook（CFO/审查部裁）
    if shots and not _is_music and _ask_genre:
        c0 = (shots[0].get("compose", {}) or {}).get("char", "")
        c0id = (chars.get(c0) or {}).get("id", os.path.splitext(os.path.basename(c0 or ""))[0])
        # 2026-12-11：7 天资产实验要求每期用全新卡（含双人合卡 comedy-*-D<n>-cast），
        # 白名单不能只认历史卡号；D 系列新卡视为本线主角（双人合卡内含主角）
        _d_series = bool(re.match(r"^comedy-[a-z0-9-]+-D\d+(-cast|-front|-threeq)?$", c0id or ""))
        if c0id and c0id not in LEAD_CHARS and not _d_series:
            errors.append(f"s1: 首镜角色是「{c0id}」，必须是主角（{'/'.join(sorted(LEAD_CHARS))}）——"
                          "首镜要给主角正面质问，不许让对方先独白施压")
        hook = spec.get("hook_line") or ""
        if hook and not any(m in hook for m in "?？"):
            errors.append(f"hook_line「{hook}」没有问号——首镜必须是当面质问，不是陈述句")

    # 9. 反转必须落地（2026-12-01 复盘：b16 第 3 镜是让步句、reveal 只有 4 个字，全片没有反转）
    #    (a) reveal_line ≥6 字，且不得是 hook_line 的子串（否则等于把首镜再念一遍）
    #    (b) end_hook 必须被念出来（b16 就是这样整条没钩子）；
    #        cta_line 2026-12-03 起允许为空：末镜那 1–1.5 秒留给反击/后果（next-plan 第 5 条），
    #        写了就必须被念出来，不许只写在字段里。
    #    (c) last_shot_type 只接受「反击 / 揭底 / 悬念」，写「让步」直接拒
    reveal = spec.get("reveal_line") or ""
    hook = spec.get("hook_line") or ""
    if not reveal and not _is_music:
        if str(spec.get("type") or "").lower() not in ("news", "remake"):
            errors.append("缺 reveal_line：没有底牌，等于没有反转")
    elif _is_music:
        nchar = 999
    else:
        nchar = len(_norm(reveal))
        # 谐音梗例外（2026-12-07）：底牌就是那一个字（"嫁" 被马听成 "驾"），
        # 强制 6 字会毁掉笑点。spec 里显式写 reveal_kind="homophone" 才放行，并留警告。
        if spec.get("reveal_kind") == "homophone" and nchar >= 1:
            warns.append(f"reveal_line「{reveal}」只有 {nchar} 字：按谐音梗放行（reveal_kind=homophone）")
            nchar = 6
        if nchar < 6:
            errors.append(f"reveal_line「{reveal}」只有 {nchar} 字，少于 6 字——底牌太短，观众记不住（b16 的 4 字教训）")
        if hook and _norm(reveal) and _norm(reveal) in _norm(hook):
            errors.append(f"reveal_line「{reveal}」是 hook_line 的子串——等于首镜再念一遍，不是反转")
    END = spec.get("end_hook") or ""
    if not _is_music and not END:
        if str(spec.get("type") or "").lower() not in ("news", "remake"):
            errors.append("缺 系列钩子 end_hook：必须写，且必须原样出现在某镜台词里")
    elif not _is_music and not any(_norm(END) in _norm(l) for l in all_lines if l):
        errors.append(f"系列钩子 end_hook「{END}」没有出现在任何一镜的台词里——只写在字段里观众一个字也听不到")
    CTA = spec.get("cta_line") or ""
    if CTA and not any(_norm(CTA) in _norm(l) for l in all_lines if l):
        errors.append(f"cta_line「{CTA}」写进了字段但没被念出来——要么删掉，要么放进末镜台词")
    LAST_TYPES = ("反击", "揭底", "悬念")
    lst = spec.get("last_shot_type") or ""
    if not lst and not _is_music and str(spec.get("type") or "").lower() not in ("news", "remake"):
        errors.append(f"缺 last_shot_type：末镜类型必须从 {'/'.join(LAST_TYPES)} 里选一个（禁「让步」）")
    elif not _is_music and str(spec.get("type") or "").lower() not in ("news", "remake") and not any(t in lst for t in LAST_TYPES):
        errors.append(f"last_shot_type「{lst}」不合格：只接受 {'/'.join(LAST_TYPES)}——末镜不许让步")

    # 10. 2026-12-03 新增（next-plan 第 2、5 条），只告警不阻塞：
    #    (a) 首镜台词禁「流程 / 规定 / 制度 / 审批」——w19 考勤表那条首镜 3 秒 49.3，物件看不见、台词全是抽象词
    #    (b) 末镜台词禁「关注」——关注口播真念 0/4，2,093 播放 0 关注；这 1–1.5 秒留给反击/后果
    if all_lines:
        first_line, last_line = all_lines[0], all_lines[-1]
        banned = [w for w in ("流程", "规定", "制度", "审批") if w in first_line]
        if banned:
            warns.append(f"首镜台词含抽象词「{'/'.join(banned)}」——首镜要给看得见的物证（打卡记录/聊天截图），不念流程制度")
        if "关注" in last_line:
            warns.append(f"末镜台词含「关注」：「{last_line[:30]}」——本版末镜留给反击/后果，不喊关注")

    check_feet_gate(spec, errors)

    for i, s in enumerate(shots, 1):
        line = s.get("line", "") or ""
        compose = s.get("compose", {}) or {}
        voice_ref = s.get("voice", "")
        silent = bool(s.get("silent") or s.get("native"))

        # 1. 音色必须登记
        v = voices.get(voice_ref) or voices.get(os.path.basename(voice_ref or ""))
        if silent:
            # 2026-12-03：新线主持人音色未审定（17-voice §八），本版只做「画面 + 字幕」，
            # 不挂音色、不合成旁白（D-20261202-11）。静默镜允许没有 voice。
            pass
        elif not voice_ref and str(spec.get("type") or "").lower() != "news":
            # 2026-12-11：新闻线用数字人驱动音频（drv-*），不是逐镜 voice；按产线分流，不套用 voice 字段要求
            errors.append(f"s{i}: 缺 voice 字段")
        elif not v and str(spec.get("type") or "").lower() != "news":
            errors.append(f"s{i}: voice「{voice_ref}」没在 assets/manifest.json 登记")

        # 2. 角色与音色性别匹配
        char = chars.get(compose.get("char", "")) or chars.get(os.path.basename(compose.get("char", "") or ""))
        if v and char:
            vsex, csex = (v.get("sex") or "").lower(), (char.get("sex") or "").lower()
            if vsex and csex and vsex != csex:
                errors.append(f"s{i}: 角色 {char.get('id')}({csex}) 挂了 {v.get('id')}({vsex}) 的音色")
            vag, cag = v.get("age") or "", char.get("age") or ""
            if vag and cag:
                try:
                    if abs(int(str(vag).strip("s岁")) - int(str(cag).strip("s岁"))) > 20:
                        warns.append(f"s{i}: 角色年龄 {cag} 与音色年龄 {vag} 差 20 岁以上")
                except ValueError:
                    pass

        # 3. 双人镜必须有第三张参考图
        if (s.get("two_shot") or s.get("prop")) and not compose.get("prop"):
            errors.append(f"s{i}: 双人镜缺 compose.prop（三参考图：场景 + 人物A + 人物B）")

        # 4. 空转预警：台词估算 + 0.5 秒 < 5 秒下限
        est = len(line) * SPEECH_CHARS_PER_SEC + 0.5
        if line and est + 0.3 < MIN_CLIP:
            warns.append(
                f"s{i}: 台词约 {est:.1f}s，低于 5 秒下限 → 单独一镜会空转 {MIN_CLIP - est:.1f}s；"
                "建议并到相邻镜或改一镜到底"
            )

    # 5b. 首帧/尾帧/动作三种提示词不许混（2026-12-07 Owner 第 2 次指正）：
    #     首帧必须是一个静止瞬间；写了 then/walks/turns toward 这类时间序列，
    #     图模型会把两个时刻各画一个人（c01 s01 就出过两个人）。
    import re as _re
    _MOTION = _re.compile(
        r"\b(then|afterwards|after that|starts? to|begins? to|walks?|walking|steps?|"
        r"tiptoes?|creeps?|crosses?|approaches?|moves? toward|turns? toward|"
        r"goes? toward|heads? toward|reaches? for|picks? up)\b", _re.I)
    for i, s_ in enumerate(spec.get("shots") or [], 1):
        _cp = (s_.get("compose") or {}).get("prompt") or ""
        _hit = _MOTION.search(_cp)
        if _hit:
            errors.append(
                f"s{i}: 首帧提示词里有运动词「{_hit.group(1)}」——首帧只能写一个静止瞬间；"
                "把动作挪到 action（视频动作），首帧只留姿势/表情/光线/机位"
                "（company/10-h3-prompt.md §三种提示词必须分开写）")
        if not (s_.get("end_prompt") or "").strip():
            warns.append(f"s{i}: 没有 end_prompt（尾帧）——首尾帧驱动会退化成只锁首帧")

    # 5.9 资产存在性（2026-12-12 新增，A7 复发：compose.prop 指向不存在的卡 → H3 自己编第二个人）
    _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for i, s_ in enumerate(shots, 1):
        comp = s_.get("compose", {}) or {}
        for key in ("char", "prop", "scene"):
            v = (comp.get(key) or "").strip()
            if not v:
                continue
            ap = v if os.path.isabs(v) else os.path.join(_root, v)
            if not os.path.exists(ap):
                errors.append(f"s{i}: {key} 指向不存在的资产 {v}（ASSET_MISSING）——模型会自己编人/编景")

    # 5.95 台词时长占比（2026-12-13 新增，告警不阻塞）：生活真相线反复栽在「台词说完太早 → 大段静音」
    _type = str(spec.get("type") or "").lower()
    for i, s_ in enumerate(shots, 1):
        _line = (s_.get("line") or "").strip()
        _d = float(s_.get("dur") or 0)
        if _line and _d >= 3:
            # 普通话 ≈0.19 s/字（VoxCPM 实测中位 0.194；IndexTTS ≈0.45）
            _est = len(_line) * 0.19
            if _est < _d * 0.6:
                warns.append(f"s{i}: 台词占比偏低（约 {_est:.1f}s / 镜长 {_d:.1f}s = {_est/_d*100:.0f}%）"
                             f"——台词说完太早会留大段静音（静音闸会拦）；改台词长度或缩短镜长，别只调时间锚")

    # 6. 碎片镜闸（2026-12-07 Owner 第 N 次强调，写进闸门）：
    #    本地 H3 单镜能出 15 秒（10-h3-prompt §9.6），30 秒的片子切成 6×5 秒是旧写法：
    #    每镜独立生成 → 脸/光/衣漂移，接缝明显。总时长 ≥25 秒却平均镜长 <8 秒 → 直接阻塞。
    _shots = spec.get("shots") or []
    _durs = []
    for _s in _shots:
        try:
            _durs.append(float(_s.get("dur") or _s.get("seconds") or 0))
        except (TypeError, ValueError):
            _durs.append(0.0)
    _total = sum(_durs)
    if str(spec.get("type") or "").lower() in ("news", "remake") or spec.get("remake"):
        pass  # 2026-12-11：新闻线段长天然 <8s；2026-12-20 CFO/审查部裁：翻拍线（type=remake / 有 remake 块）按原片快切节奏（A 案 30 镜×1.42s）→ 碎片镜闸不适用；改由 remake 块通用校把关
    elif len(_durs) >= 2 and _total >= 25 and _total / len(_durs) < 8:
        errors.append(
            f"碎片镜：{_total:.0f}s 被切成 {len(_durs)} 镜（平均 {_total/len(_durs):.1f}s）。"
            "H3 单镜可出 15 秒（10-h3-prompt §9.6），改成 ≤3 镜、每镜 12–15 秒一镜到底；"
            "把多句台词用「……」串成一条口播写进 action 的 0-5/5-10/10-15 时间轴"
        )

    # 6.5 翻拍线（2026-12-20 CFO/审查部裁 D）：type=remake 或带 remake 块 → 通用校 + remake 规格必填
    #     不套 comedy hook / 碎片镜闸；保留：start/end 连续无重叠、line/ref/seed、remake 块完整
    #     （source_id/source_url/our_shots/our_duration_s、30 镜/42.6s/均值 1.42/29 切点/密度≥原×0.7、对位表）
    _is_remake = (str(spec.get("type") or "").lower() == "remake") or bool(spec.get("remake"))
    if str(spec.get("type") or "").lower() == "news" and spec.get("remake"):
        errors.append("翻拍内容不得用 type=news 绕过：news 且带 remake 块 → 必须改 type=remake（CFO/审查部 2026-12-20）")
    if _is_remake:
        _rm = spec.get("remake") or {}
        if not isinstance(_rm, dict) or not _rm:
            errors.append("remake 块缺失：type=remake 必须带 remake{source_id,source_url,our_shots,our_duration_s,...}（翻拍来源/规格留痕；不得用 type=news 绕过）")
        else:
            _req = {
                "source_id": ("source_id", "source"), "source_url": ("source_url",),
                "source_reversal": ("source_reversal",), "our_reversal": ("our_reversal",),
                "rewritten_lines": ("rewritten_lines",), "fictional_note": ("fictional_note", "fictional"),
                "bgm": ("bgm", "music"), "our_shots": ("our_shots",), "our_duration_s": ("our_duration_s",),
            }
            for _k, _alts in _req.items():
                _v = next((_rm.get(a) for a in _alts if _rm.get(a) not in (None, "", [])), None)
                if _v is None:
                    errors.append(f"remake 块缺 {_k}（必填；审查部 12-20 清单：source/url/source_reversal/our_reversal/rewritten_lines/fictional/bgm）")
            try:
                if _rm.get("our_shots") is not None and int(_rm.get("our_shots")) != len(_shots):
                    errors.append(f"remake.our_shots={_rm.get('our_shots')} ≠ 实际镜数 {len(_shots)}（对位表/规格不一致）")
            except (TypeError, ValueError):
                errors.append(f"remake.our_shots 不是数字：{_rm.get('our_shots')!r}")
            try:
                if _rm.get("our_duration_s") is not None and abs(float(_rm.get("our_duration_s")) - _total) > 0.5:
                    errors.append(f"remake.our_duration_s={_rm.get('our_duration_s')} ≠ 镜长合计 {_total:.2f}s（±0.5s）")
            except (TypeError, ValueError):
                errors.append(f"remake.our_duration_s 不是数字：{_rm.get('our_duration_s')!r}")
            if _shots and _rm.get("our_shots") is not None:
                try:
                    _mean_s = _total / max(1, len(_shots))
                    _m_exp = _rm.get("our_mean_shot_s")
                    if _m_exp is not None and abs(float(_m_exp) - _mean_s) > 0.05:
                        errors.append(f"remake.our_mean_shot_s={_m_exp} ≠ 实际均值 {_mean_s:.2f}s（30 镜/42.6s/均值 1.42 应自洽）")
                except (TypeError, ValueError):
                    pass
            _cuts = max(0, len(_shots) - 1)
            if _cuts and _total > 0:
                _cpm = _cuts / _total * 60.0
                _src_cpm = _rm.get("source_cuts_per_min")
                try:
                    if _src_cpm is not None and _cpm < 0.7 * float(_src_cpm):
                        errors.append(f"翻拍切点密度 {_cpm:.1f}/min < 原片×0.7（{0.7*float(_src_cpm):.1f}）——快切节奏没保住")
                except (TypeError, ValueError):
                    pass
                if not (_rm.get("cut_map_note") or _rm.get("cut_map")):
                    errors.append("remake 块缺 cut_map_note/对位表（29 切点=每镜 start/end；无对位表无法查 E4 快切）")
            # 2026-12-24 夜班 红线（§M 台词全重写）：逐句 台词 vs 原片 ASR 连续相同 ≥8 字 = 打回
            _src_asr = _rm.get("source_asr") or ""
            if not _src_asr:
                _su = str(_rm.get("source_url") or "")
                _m = __import__("re").search(r"(research/[^\s（(]+?)\.\{[^}]*asr\.txt", _su)
                if _m:
                    _src_asr = _m.group(1) + ".asr.txt"
                else:
                    _m = __import__("re").search(r"(research/[^\s，,）)]+asr\.txt)", _su)
                    if _m:
                        _src_asr = _m.group(1)
            _asr_txt = ""
            if _src_asr:
                _ap = _src_asr if __import__("os").path.isabs(_src_asr) else __import__("os").path.join(ROOT, _src_asr)
                try:
                    _asr_txt = open(_ap, encoding="utf-8").read()
                except Exception:
                    _asr_txt = ""
            if _asr_txt:
                import re as _re2
                def _nrm2(x):
                    return _re2.sub(r"[\s，。！？、；：,.!?;:\"'“”‘’（）()\-—…]", "", x or "")
                _srcn2 = _nrm2(_asr_txt)
                def _lcs2(a, b):
                    best = 0
                    dp = [0] * (len(b) + 1)
                    for i in range(len(a)):
                        nd = [0] * (len(b) + 1)
                        for j in range(len(b)):
                            if a[i] == b[j]:
                                nd[j + 1] = dp[j] + 1
                                if nd[j + 1] > best:
                                    best = nd[j + 1]
                        dp = nd
                    return best
                for _s2 in _shots:
                    _ln2 = _nrm2(_s2.get("line") or "")
                    if not _ln2:
                        continue
                    _L2 = _lcs2(_ln2, _srcn2)
                    if _L2 >= 8:
                        errors.append(f"翻拍红线：镜{_s2.get('n')} 台词与原片连续相同 {_L2} 字（≥8=打回；§M 台词全重写）: {_ln2[:20]}")

        _hs = spec.get("hook_sec")
        if _hs is None:
            errors.append("remake 缺 hook_sec（首镜钩子秒，0–3.0s）")
        else:
            try:
                if not (0.0 <= float(_hs) <= 3.0):
                    errors.append(f"hook_sec={_hs} 越界（0–3.0s；翻拍首镜钩子 ≤3.0s）")
            except (TypeError, ValueError):
                errors.append(f"hook_sec 不是数字：{_hs!r}")
        # start/end 连续无重叠，0 → 总长（对位表 / 剪点）
        _prev_end = None
        for _i2, _s2 in enumerate(_shots, 1):
            if "start" not in _s2 or "end" not in _s2:
                continue
            try:
                _st = float(_s2.get("start")); _en = float(_s2.get("end")); _du = float(_s2.get("dur") or _en - _st)
            except (TypeError, ValueError):
                errors.append(f"s{_i2}: start/end/dur 不是数字（翻拍对位表必填）")
                continue
            if _st < -1e-6 or _en <= _st:
                errors.append(f"s{_i2}: start/end 非法（{_st}–{_en}）")
            if abs((_en - _st) - _du) > 0.05:
                errors.append(f"s{_i2}: end-start={_en-_st:.2f}s ≠ dur={_du:.2f}s（对位表不一致）")
            if _prev_end is not None and _st < _prev_end - 0.03:
                errors.append(f"s{_i2}: start={_st} 与上一镜 end={_prev_end} 重叠")
            elif _prev_end is not None and abs(_st - _prev_end) > 0.03:
                errors.append(f"s{_i2}: start={_st} 与上一镜 end={_prev_end} 断档（应连续）")
            _prev_end = _en
        if _prev_end is not None and abs(_prev_end - _total) > 0.3:
            errors.append(f"末镜 end={_prev_end} ≠ 镜长合计 {_total:.2f}s（对位表收口不一致）")
        if _shots and "start" in _shots[0]:
            try:
                if abs(float(_shots[0]["start"])) > 0.03:
                    errors.append(f"首镜 start={_shots[0]['start']} ≠ 0（必须从 0 起）")
            except (TypeError, ValueError):
                pass

    # 2026-12-15 值班（c23 v1 根因翻案）：**h3_prompt 漏 <d> 台词锚 + prompt 过短** →
    # tela native 口播读成乱码（ASR 0.14/0.13）。通过件 c21/c22/c28/c29 每镜 6–7 锚、964–1457 字。
    # 校验：① 有 line 的镜必须含 <d> 锚（否则 ERROR）② 锚数 < max(2, ceil(句数×0.5)) → warn
    #       ③ 长度 < 950 字 → warn ④ 字/秒 超出 4–8.5 → info warn
    for _i, _s in enumerate(_shots, 1):
        try:
            _hp = _s.get("h3_prompt") or ""
            _ln = (_s.get("line") or "").strip()
            if not _ln:
                continue
            if not _hp.strip():
                # 2026-12-15 07:20 修（执行会话）：**音频驱动镜（ComfyUI h3_audio_drive）本来就没有 h3_prompt**——
                # 台词由 drv 音频驱动口型（news 线 5 改 8 / 用气 / 长口播）。NO_D_ANCHOR 只适用于 tela 原生口播
                # （有 h3_prompt 的镜）。不跳过会把所有音频驱动 spec 判 FAIL（12-14 入籍 timeline / 12-15 用气 / 长口播）。
                continue
            _n = len(re.findall(r"<d>", _hp))
            _parts = [x for x in re.split(r"[。？！?!…／/\n]+", _ln) if x.strip()]
            if _n == 0:
                errors.append(
                    f"NO_D_ANCHOR s{_i}: h3_prompt **没有任何 <d> 台词锚**（c23 v1 因此 ASR 0.14）——"
                    "每句台词都要写 `<d>…</d>` 锚（参考 c21/c22：每镜 6–7 锚、prompt ≥950 字）")
            else:
                _need = max(2, -(-len(_parts) // 2))
                if _n < _need:
                    warns.append(f"s{_i}: <d> 锚 {_n} 条 < 句数 {len(_parts)} 的一半（{_need}）→ 口播可能漂")
                # 2026-12-20 审查部 02:58：字数按镜长分档（替代统一 600）：
                #   1–2s ≥300（<300 只 warn，不 FAIL）；2–4s ≥450；≥4s ≥600；必含 <d> 锚（上面已校）
                _hd = 0.0
                try:
                    _hd = float(_s.get("dur") or _s.get("seconds") or 0)
                except (TypeError, ValueError):
                    _hd = 0.0
                if _hd < 2.0:
                    _floor, _hard, _warn_at = 300, False, 300
                elif _hd < 4.0:
                    _floor, _hard, _warn_at = 450, True, 675
                else:
                    _floor, _hard, _warn_at = 600, True, 950
                _hl = len(_hp)
                if _hl < _floor:
                    if _hard:
                        errors.append(
                            f"s{_i}: h3_prompt 仅 {_hl} 字（**硬下限 {_floor}**（{_hd:.1f}s 档）；通过件 ≥{_warn_at}）→ "
                            "细节不足会让 tela 口播跑偏（c24 v1 636 字→t02 近无声）")
                    else:
                        warns.append(f"s{_i}: h3_prompt 仅 {_hl} 字（1–2s 短镜建议 ≥{_floor}；<{_floor} 仅告警）")
                elif _hd >= 2.0 and _hl < _warn_at:
                    warns.append(f"s{_i}: h3_prompt 仅 {_hl} 字（通过件 ≥{_warn_at}）→ 画面/口播细节不足")
                try:
                    _cps = len(_ln) / float(_s.get("dur") or 0)
                    if _cps > 8.5 or _cps < 4.0:
                        warns.append(f"s{_i}: 字速 {_cps:.1f} 字/s（参考 4–8.5）")
                except Exception:
                    pass
        except Exception:
            pass

    # 2026-12-16 10:20 主管：**DH 段台词长度硬约束**（C1 longform-04 dh01 45 字 / dh09 60 字被放过 → 会截尾）
    # 引擎格：wav ≤5.0s → clip 5.167（封顶 5.875）；4.5 字/秒 → **>27 字必超格（ERROR）；24–27  warn**
    for _i, _s in enumerate(spec.get("shots") or [], 1):
        if str(_s.get("kind") or "") != "dh":
            continue
        _ln = (_s.get("line") or "").strip()
        if not _ln:
            continue
        _n = len(_ln)
        # 实测 TTS 语速 ~5.9 字/秒（ep1 dh04 30 字/5.12s 能过）→ 上限 = 6.0×dur + 2；
        # **超 6.0×dur → 必超引擎格 → ERROR**（C1 dh01 45 字/5.17s、dh09 60 字/5.17s = 8.7/11.6 字/秒）
        _d = float(_s.get("dur") or 0)
        if _d > 0 and _n > 6.0 * _d + 2:
            errors.append(f"s{_i}: **DH 段台词 {_n} 字 / {_d}s = {_n/max(_d,0.01):.1f} 字/秒 > 引擎上限**（≈6.0 字/秒；"
                          f"≤{6.0*_d+2:.0f} 字）→ 必拆段或改图表旁白（否则截尾）")
        elif _d > 0 and _n > 5.2 * _d:
            warns.append(f"s{_i}: DH 段台词 {_n} 字 / {_d}s = {_n/max(_d,0.01):.1f} 字/秒（偏快，建议 ≤{5.2*_d:.0f} 字）")

    # 2026-12-15 值班：punch 时点要与「末句结束」自洽（c22 freeze_start 15.1 而末句 15.28 → 实装后移 0.19s）
    _punch = spec.get("punch") or {}
    if _punch and _shots:
        try:
            _tot = sum(float(x.get("dur") or 0) for x in _shots)
            _fs = float(_punch.get("freeze_start") or 0)
            if _fs and _fs > _tot + 0.2:
                warns.append(
                    f"punch.freeze_start={_fs} > 镜头总长 {_tot:.2f} → **定格实际不生效**"
                    "（tela_assemble 定格永远从 joined 末尾开始；建单需 Σshots ≥ 末句结束+0.05）")
            if _fs and _fs < _tot - 1e-6:
                warns.append(
                    f"punch.freeze_start={_fs} < 镜头总长 {_tot:.2f} → 定格会压住末句尾；"
                    "规范应为 freeze_start ≥ 末句结束 +0.05s（改 spec，或装配后按实测改并留痕）")
            # 末句估算（0.21s/字）：超过末镜时长 → 念不完
            _last = _shots[-1]
            _ll = str(_last.get("line") or "")
            # 双人对白（带「／」或「：」角色标记）语速快于单人 0.21s/字 → 只对单人独白估
            _chars = sum(1 for c in _ll if c.strip() and c not in "，。？！、…：；,.?!")
            _est = _chars * 0.21
            if ("／" not in _ll and "：" not in _ll) and _est > float(_last.get("dur") or 0):
                warns.append(
                    f"末镜台词约 {_chars} 字 ×0.21 = {_est:.2f}s > 镜长 {float(_last.get('dur') or 0):.2f}s → 末句可能念不完/被切")
        except Exception:
            pass

    if warns:
        print("警告：")
        for w in warns:
            print("  -", w)
    if errors:
        print("阻塞：")
        for e in errors:
            print("  -", e)
        print(f"\nFAIL {os.path.basename(spec_path)}：{len(errors)} 项阻塞")
        sys.exit(1)
    print(f"PASS {os.path.basename(spec_path)}（{len(shots)} 镜，{len(warns)} 条警告）")


if __name__ == "__main__":
    main()