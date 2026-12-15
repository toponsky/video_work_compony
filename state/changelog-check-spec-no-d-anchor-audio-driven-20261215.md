# 变更记录 · check_spec 的 NO_D_ANCHOR 规则放过音频驱动镜（2026-12-15 07:20，执行会话）

## 问题
- 2026-12-15 早上新增的 `NO_D_ANCHOR` 规则（93c294d/af7bbe7）**对所有带 line 的镜要求 `h3_prompt` 必须有 `<d>` 锚**；
  但**音频驱动镜（ComfyUI `h3_audio_drive`）本来就没有 `h3_prompt`**（台词由 drv 音频驱动口型）→
  12-14 入籍 timeline（8 镜）、12-15 news-gas（9 镜）在新规则下**全部 FAIL**（`NO_D_ANCHOR` 5 项/8 项），长口播 spec 也被判 53 项阻塞。

## 改法
- `scripts/check_spec.py` 的 NO_D_ANCHOR 段：`if not _hp.strip(): continue`（无 h3_prompt 的镜跳过锚/长度校验；
  tela 原生口播有 h3_prompt，照旧校验锚数与长度）。

## 回归
- `20261214-news-naturalisation-timeline.json` → **PASS**（8 镜，9 警告）
- `20261215-news-gas.json` → **PASS**（9 镜，10 警告）
- `20261215-longform-01.json` → **PASS**（55 镜，56 警告）
- tela 原生 spec（c21/c22/c23/c24/c28/c29）**未受影响**（它们有 h3_prompt，锚校验照跑）

## 回滚
- 删掉 `if not _hp.strip(): continue` 三行即可（单点）。

## 备注
- 这是**修回归**不是放宽：c23 v1 的根因是「tela 原生 spec 有 h3_prompt 但漏锚」，与「音频驱动镜没有 h3_prompt」是两回事；
  建议开发部在规则注释里写明适用范围（tela 原生）。
