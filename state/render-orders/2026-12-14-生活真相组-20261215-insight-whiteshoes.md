# 渲染交接单 · 生活真相组 · 20261215-insight-whiteshoes（《白鞋洗完别暴晒》15.0s / 3 镜）

> 交付执行会话 `session-dc0f1373-4aa6-4f1e-b271-23b7f5c5e72b`。**本单唯一有效**。
> 依据：`demands/2026-12-15-insight-spec.md`（市场部/CFO 指定 12-15 选题）+ `demands/2026-12-14-tonight.md` 第 2 条（`test_only=true`，CFO 特批 1 条）。
> 去向 **12-15 08:30 slot2**（新闻若空 → 只发 slot2）。**23:30 上卡 / 00:10 出片+双闸 / 00:30 G5**。闸门 `company/23-quality-gate.md`。

## 0. 头部

| 项 | 值 |
|---|---|
| 组名 / slug | 生活真相组 / `20261215-insight-whiteshoes` |
| 片名 | 《白鞋洗完别暴晒》 |
| spec | `content/2026-12-15/20261215-insight-whiteshoes.json`，`check_spec` **PASS**（`TESTONLY_OVERRIDE 已按特批放行`；3 条无 end_prompt 已知警告；**台词占比告警清零**，21/21/20 字） |
| `demand` | `signal` + `evidence`（查不到→test_only:true）+ **`cfo_override: D-20261214-20 ③ 特批 1 条`** |
| G0 | **已签** 2026-12-14T20:09:44（`--local-only`） |
| 图片 | 3 定稿 + **1 张返工**（s03 去围裙统一着装）= **4 张 / $0.1778** |
| 引擎 | `tela`（3 镜串行，H3 原生口播，`<d>` 锚） |

## 1. 一句话

15.0s / 3 镜（5.0/5.0/5.0）：**镜1（证据镜，首帧即两双同框）** 左双白鞋**泛黄发暗**、右双**雪白**；**镜2** 她蹲在阳台举泛黄鞋对照白鞋——「白鞋不是晒白的，是晒黄的，一黄就白不回来了」；**镜3** 冲净+包层纸巾+阴干（做法）+ 末句「转给那个洗完鞋就晒的」。

## 2. 素材表（**静帧已出、G0 已签，不再出图**）

| 类型 | 路径 | 状态 |
|---|---|---|
| s01（证据镜） | `content/output/20261215-insight-whiteshoes/stills/s01.png` | sha256 `8e7d4c0c…`（两双同框；官方 subject_ratio **15.16%**） |
| s02 | `.../stills/s02.png` | sha256 `01b3b253…`（阳台举鞋对比；**16.31%**） |
| s03 | `.../stills/s03.png` | sha256 `5e73050c…`（包纸巾阴干；**15.78%**，**去围裙版**，与 s02 同为灰T；原围裙版 `_alt/s03-apron.png`） |
| 尾帧 | 无（first-frame 驱动，**必须 `--allow-no-end`**） | — |
| G0 | `.../stills/.feet-checked` | 2026-12-14T20:09:44 |
| 视频 prompt | **spec `shots[].h3_prompt`（含 `<d>[Chinese]` 锚）**；另存 `prompts/t01–t03.v1.txt` | 已有 |

**主体判据（本单线）**：官方 `subject_ratio.py` 成片 **0/1/2/3s 四点取最低 ≥10%**；静帧初测 15.16/16.31/15.78%。

## 3. 逐镜表

| 镜 | 首帧 | 时长 | 景别 | 动作 | 台词（逐字，21/21/20 字） | seed |
|---|---|---|---|---|---|---|
| 1 | `stills/s01.png` | **5.0s** | 高位中近景（两双满画）/轻推 | 手入画点泛黄鞋→敲鞋头→移去点白鞋→停住 | 左边这双鞋边都发暗了，右边这双还雪白雪白的 | 86120560 |
| 2 | `stills/s02.png` | **5.0s** | 中近景（胸上）/轻推 | 举起泛黄鞋转给光看→并持白鞋→轻摇头→看镜头 | 白鞋不是晒白的，是晒黄的，一黄就白不回来了 | 86120570 |
| 3 | `stills/s03.png` | **5.0s** | 中景（头到腰）/结尾推近脸 | 纸巾压贴鞋面→抚平边→放上晾衣架→点头 | 冲净包层纸巾阴干。转给那个洗完鞋就晒的 | 86120580 |

**时长**：15.0s（±0.6）。台词占比 21/21/20 字 ≈ 80%/80%/76%（check_spec 告警已清）。

## 4. 渲染与装配

```bash
cd /Users/yimingliu/视频翻拍公司
SPEC=content/2026-12-15/20261215-insight-whiteshoes.json
S=content/output/20261215-insight-whiteshoes
python3 scripts/tela_shot.py --spec $SPEC --shots 1,2,3 --out-dir $S \
  --steps 25 --size 704x1280 --audio generate --allow-no-end --wait-lock 1800
python3 scripts/tela_assemble.py --spec $SPEC --clips $S/clips --out $S/final.mp4 --no-bgm
python3 scripts/strict_qc.py --spec $SPEC --video $S/final.mp4 --out $S/qc.json   # 不许 --no-asr
```

## 5. 验收线（逐条写进 render-report）

| 项 | 线 |
|---|---|
| 分辨率/时长 | 1080×1920 / 15.0±0.6s |
| motion / 口播 | motion ≥1.0；逐镜口播 **≥0.45**，**禁 `--no-asr`** |
| 峰值/响度/音画差 | ≤−1.0dB / ≥−20 LUFS / ≤0.15s |
| `evidence_on_screen_s` | spec 为 **null（D-05）**；实测填秒数（≤4.0），三处一致 |
| **主体占比（判据）** | `scripts/subject_ratio.py` 成片 **0/1/2/3s 四点取最低 ≥10%**；数值写回执/qc |
| 240px 可辨 | 镜1 抽帧缩 240px：左泛黄 vs 右雪白 可辨 |
| 静音闸 | gate `-50dB:d=1.5` 无 ≥1.5s 段；说后余静 ≤0.7s 安全线 |
| 尾段 | 末句「冲净包层纸巾阴干。转给那个洗完鞋就晒的」**末 2.5s 单独 ASR 复验** |
| 红线 | **只说泛黄、白不回来**，**绝不涉健康**；无屏幕数字/价签/品牌 logo |
| G4/G5 | fails=[] / 六项由我签 |

## 6. 已知偏差与风险

1. **无尾帧**：必须 `--allow-no-end`。
2. **场景是阳台/洗衣区（非厨房）**：`compose.scene` 仍沿用 `insight-kitchen` 占位仅为资产存在性过闸，实际首帧由 `stills/s01–s03.png` 决定——**不要用 scene 图替换**。
3. **s03 是去围裙返工版**（与 s02 同为灰T）；若成片镜2/镜3 服装又不一致（如 s03 被 H3 画出围裙）→ 报我判 FAIL。
4. **镜1 是两双鞋特写（无人物）**；H3 若把镜1 拉远导致 subject_ratio 跌破 10% → 报我，不许自行改 spec。
5. 背景差异：s02 阳台有城市楼景、s03 有绿植窗台——同阳台不同角度，已知接受；若判「换场地」我按 FAIL 处置。

## 7. 引擎留痕（25 号文 §5）

render-report 写：机时（逐镜+合计）/ 实出时长·分辨率·帧数 / seed 86120560·70·80 + `--audio generate` + h3_prompt / 失败原因与重试次数（同参数最多 2 次）。

## 8. 交付与回执

- `content/output/20261215-insight-whiteshoes/final.mp4`、`qc.json`（fails 空、**不写** human_checked）、`render-report.md`
- `_inbox/生活真相组.md` 追加 DONE/REJECTED；`session_send` 回 `session-14096dea-87a2-4074-a79e-6bfc0cdf9bc1`

---

## 9. 修订 A（2026-12-14 20:2x，主管 20:1x 两处要求）

- **spec 加 `scene_note`**：`实景=阳台/洗衣区（待洗衣物区，非厨房）；compose.scene 仅作资产存在性占位，首帧以 stills/s01–s03 为准`（顶层 + 每镜 compose 各一份）；`check_spec` 复跑 PASS。**交接单不再单独承担这个说明——机器读的 spec 里也有。**
- **`--no-bgm` 静音实测口径**：装配后必须报 `silencedetect` **最长静音秒数**（不是"通过"）。已知对照：grease 21/21/21 字 → 实测 **0.60s**；N1 19/17/19 字（17 字镜）→ **1.44s**。本条 21/21/20 字、锚 0.5/0.4/0.3，**预估 0.6–1.0s**；**若实测 >1.2s → 加一层 −22dB 床垫（不遮旁白）**，执行会话别自行剪台词/画面。
- **G5 新规（D-20261214-12）**：本条是生效后第一张签核单——G5 前必须跑 `python3 scripts/gate_align.py --slug 20261215-insight-whiteshoes`，并在 `g5-evidence.md` 写 `gate_align: GATE_ALIGN SUMMARY <N> OK / 0 FAIL`；**不写=签核无效**。
