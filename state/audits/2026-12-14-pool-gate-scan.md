# 池内/已签存量 gate_align 全扫（2026-12-14 10:50，CFO 令 18:00 前）

## 一、缓冲池（`state/buffer.json`，10 正选 + 1 备）
```
10 条全部 GATE_ALIGN_OK / 0 FAIL
b3｜washveg｜toothpaste｜v12｜v6b｜ricepot｜egg｜wrapfilm｜v11｜c19-deposit
```
**结论：池里没有「一进队列就挂」的片子。**

## 二、更大范围：所有「已签核」输出目录（45 个）
```
43 OK / 2 FAIL
FAIL 20261211-news-naturalisation  VO_QC_FAIL LUFS_OUT −15.0（目标 −16.0±0.5）
FAIL 20261211-news-saving          VO_QC_FAIL LUFS_OUT −15.0（目标 −16.0±0.5）
```
**两条都是 12-11 已发布片**，制作时的响度标准是 **−15 LUFS**，而 `vo_qc.py` 按 12-14 新标准 **−16±0.5** 判 → 属「标准变更后回溯判旧片」。

## 三、处理
```
① 池内 10 条：**不补不删**，全部可进队列
② 2 条已发布片：**不追溯、不重渲**（已发布内容不因标准变更回炉）
③ 已实现：`gate_align.py --published`（或队列里 status=published）→ VO/响度类差异**只告警不判 FAIL**
```
GATE_ALIGN_OK 20261211-news-saving（1 warn）
  ~ VO_QC_LEGACY LUFS_OUT -15.0（目标 -16.0±0.5）
```
```
**依据**：标准是往前执行的，不是往回改的。**今天的闸不该把昨天的合规判成不合规。**
