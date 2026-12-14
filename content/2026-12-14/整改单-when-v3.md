# 整改单 · 入籍 explainer when 段 v3（2026-12-14 03:15）

> 背景：v1（签字手+幻觉中文）/ v2（站立记者+场景跳）两次 FAIL → 12-14 slot1 空、顺延 12-15（值班 03:13 判 C）
> 范围：**只重做 when 段**（11.334–23.376s，289 帧）；其余 4 段（hook/what/who/unclear）已核无幻觉，复用

## 一、v3 两条改动

### 1) 台词改写（避开高动作词，语义等价）
| 版本 | 台词 |
|---|---|
| v1/v2 | 关键看生效日。法案草案写的是：**由部长用命令指定生效日期，可以分批生效**；具体日期，官方还没公布。 |
| **v3** | 关键看生效日。草案写的是：**生效日期目前没有公布，可以分批生效。具体哪天，官方还没说。** |

- 去掉「命令指定/签署」这类会被模型画成动作的词
- 语义不变：① 生效日未公布 ② 可分批生效 ③ 具体日期官方没说
- 新台词已写入 spec（`shots[f-when].line`）+ 字幕 3 条（11.35–23.35）

### 2) Prompt 改「正向锁死」为主（负向只留最低）
`v1/prompts/dh-lock-when-v3.txt`
```
同一间冷蓝色多屏新闻演播室，同一个女主播始终坐在新闻播报台后，固定中景，一个连续镜头，
不切镜、不换机位；她双手平放在桌面上拿着新闻稿，身体不动，只有头部自然点头、嘴型跟着说话、
眼神看向镜头；画面内只有她一个人…
same seated female presenter behind the news desk, same cold-blue multi-screen studio,
fixed medium shot, single continuous take, hands resting on the desk holding the script,
no other person in frame, no cut, no camera movement.
```
**依据**（值班 03:12 认知）：负向只能禁「已知画面」，禁不掉语义联想；**正向描述比负向清单可靠**。
**另加身份锁（值班 03:14 要求）**：`same female presenter as the other four segments, identical wardrobe and hair` —— when 是唯一重渲段，防撞脸/换装。

## 二、执行（明早 / 卡空窗口）
```
python3 scripts/h3_audio_drive.py \
  --image content/output/20261210-news-car-export/v5/v5irl/single-f.png \
  --audio $V/drv/when-v3.wav \
  --prompt $V/prompts/dh-lock-when-v3.txt \
  --out $V/dh-when-v3.mp4 --w 704 --h 1280 --seed 20261252 --exact
```
前置：先用新台词跑 1 句 VoxCPM → `vo/when-v3.wav` → 裁静音归一化 → `drv/when-v3.wav`（289 帧/12.042s）
出片后：抽 3/6/9/11/12s 五帧核「全程坐播、无他人、无手部/文书特写」→ PASS 才进重装配

## 三、验收
- 五段规格全 704×1280；when 289 帧/12.042s
- 静音闸 PASS；锚点 5/5；HOOK ASR 含「八年」「排第几」
- 成片级 ASR 含新台词关键词「生效日期/分批生效/官方还没说」
- 重签 G5（旧签随 v1/v2 作废）

## 四、时间
when 重渲 15–18 分钟；重装配 5 分钟；闸+ASR 8 分钟 → **单段返修 ≈30 分钟**，12-15 08:30 可发（若 12-15 无更优当日选题）。
