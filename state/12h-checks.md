
## 2026-12-16 23:36 GMT 12h 判点
- 毛衣别挂着晾（20261216-insight-sweater / insight / 发布 2026-12-16 08:35 UTC / 15.0h）：播放 339，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日insight, n=5）中位：播放 412，完播 0.2225，AVG 9.3s → 正常（完播/AVG 未采到）  完播/AVG 未采到
- 会计费一年涨 13.8%、快递涨 13%：爱尔兰服务业价格 Q3 同比涨 1%（20261216-news-sppi / news / 发布 2026-12-16 08:33 UTC / 15.1h）：播放 509，完播率 None，AVG Nones，点赞 1，评论 0，转发 0；基线（近7日news, n=5）中位：播放 271，完播 0.0423，AVG 17.2s → 正常（完播/AVG 未采到）  完播/AVG 未采到

本轮 2 条，异常 0 条

## 2026-12-17 00:39 GMT 12h 判点
- 先交押金（20261213-c19-deposit / c19 / 发布 2026-12-16 12:31 UTC / 12.1h）：播放未采到（0 占位），完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c19, n=0）中位：播放 None，完播 None，AVG Nones → **未核（数据缺：UNVERIFIED_SPH_DOWN；sph 300342 未采到，0 为占位）**（完播/AVG 未采到）  完播/AVG 未采到

本轮 1 条，异常 0 条

## 2026-12-17 00:45 GMT 12h 判点
- 先交押金（20261213-c19-deposit / c19 / 发布 2026-12-16 12:31 UTC / 12.2h）：播放未采到（0 占位），完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c19, n=0）中位：播放 None，完播 None，AVG Nones → **未核（数据缺：UNVERIFIED_SPH_DOWN；sph 300342 未采到，0 为占位）**（完播/AVG 未采到）  完播/AVG 未采到、数据缺失/无基线，不可判定

本轮 1 条，异常 0 条

## 2026-12-17 00:46 GMT 12h 判点
- 先交押金（20261213-c19-deposit / c19 / 发布 2026-12-16 12:31 UTC / 12.2h）：播放未采到（0 占位），完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c19, n=0）中位：播放 None，完播 None，AVG Nones → **未核（数据缺：UNVERIFIED_SPH_DOWN；sph 300342 未采到，0 为占位）**（完播/AVG 未采到）  完播/AVG 未采到、数据缺失/无基线，不可判定

本轮 1 条，异常 0 条


---

## 2026-12-17 01:30 更正（审查部 01:18/01:25 判 + 协调员复核）— c19 12h 三轮「0/正常」作废
- 00:39 / 00:45 / 00:46 三轮 c19 行写的「播放 0 → 正常/不可判定」**作废**：`state/views-12h.log` 00:21:48 / 00:36:32 均 `snapped=0 UNVERIFIED_SPH_DOWN(sph 300342)` → **未采到**，中台「0」是 `sync_company` 标题匹配 bug（P-12），不是真 0。
- **c19 12h 判词 = 未核（数据缺；UNVERIFIED_SPH_DOWN）**；播放侧 T+3h = 1,203（Pi 原始 DB）→ 同档正常量级、非低播放/非内容失败；完播/AVG 未采、基线 n=0；**恢复后补采 12h；T+24h 复核**。不触发内容复看。
- **c29（06:10）预计同**：sph 未恢复 → 未核；Pi 原始 DB 可查 T+3h。
- **P-11 已修**：`scripts/check_12h.py`（01:28）——`UNVERIFIED_SPH_DOWN` → 写「未核（数据缺：UNVERIFIED_SPH_DOWN；0 为占位）」；真 0（已采到且=0）才判异常；基线 n=0 不默认正常；输出 `[snap=…]`。changelog `state/changelog-check-12h-p11-20261217.md`。
- **P-12**（sync_company 标题匹配漏配记 0 → 修匹配 + 回补）/ **P-13**（12h/48h 判点表加 `data_ok`/`match_method`/`raw_views`）→ 已转开发部。

## 2026-12-17 06:13 GMT 12h 判点
- 就尝一只（20261214-c29-onebite / c29 / 发布 2026-12-16 18:09 UTC / 12.1h）：播放 0，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c29, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据缺：UNVERIFIED_SPH_DOWN；sph 300342 未采到，0 为占位）（完播/AVG 未采到）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  完播/AVG 未采到、未核（数据缺：UNVERIFIED_SPH_DOWN）

本轮 1 条，异常 0 条

## 2026-12-17 11:19 GMT 12h 判点
- 就尝一只（20261214-c29-onebite / c29 / 发布 2026-12-16 18:09 UTC / 17.2h）：播放 1098，完播率 0.3418，AVG 13.4s，点赞 0，评论 0，转发 0；基线（近7日c29, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title
- 先交押金（20261213-c19-deposit / c19 / 发布 2026-12-16 12:31 UTC / 22.8h）：播放 1485，完播率 0.402，AVG 11.8s，点赞 0，评论 0，转发 0；基线（近7日c19, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title

本轮 2 条，异常 0 条

## 2026-12-17 11:19 GMT 12h 判点
- 就尝一只（20261214-c29-onebite / c29 / 发布 2026-12-16 18:09 UTC / 17.2h）：播放 1098，完播率 0.3418，AVG 13.4s，点赞 0，评论 0，转发 0；基线（近7日c29, n=12）中位：播放 2841.5，完播 0.5263，AVG 13.4s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放
- 先交押金（20261213-c19-deposit / c19 / 发布 2026-12-16 12:31 UTC / 22.8h）：播放 1485，完播率 0.402，AVG 11.8s，点赞 0，评论 0，转发 0；基线（近7日c19, n=12）中位：播放 2841.5，完播 0.5263，AVG 13.4s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 2 条，异常 2 条

## 2026-12-18 07:16 GMT 12h 判点
- 我妈寄了一床棉被（20261216-c24-quilt-3shot / c24 / 发布 2026-12-17 18:05 UTC / 13.2h）：播放 173，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c24, n=13）中位：播放 2606，完播 0.513，AVG 13.0s → 异常: 低播放（完播/AVG 未采到）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  低播放、完播/AVG 未采到
- 我妈寄了二十斤腊肠（20261216-c23-sausage-3shot / c23 / 发布 2026-12-17 12:57 UTC / 18.3h）：播放 173，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c23, n=13）中位：播放 2606，完播 0.513，AVG 13.0s → 异常: 低播放（完播/AVG 未采到）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  低播放、完播/AVG 未采到
- 保鲜膜别直接盖热菜（20261213-insight-wrapfilm / insight / 发布 2026-12-17 08:33 UTC / 22.7h）：播放 2295，完播率 0.2326，AVG 7.4s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 412.5，完播 0.2105，AVG 8.7s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 爱尔兰房价一年涨 4.4%：中位价 40.3 万欧元，都柏林 50 万（20261217-news-rppi / news / 发布 2026-12-17 08:31 UTC / 22.8h）：播放 180，完播率 0，AVG 1.9s，点赞 0，评论 0，转发 0；基线（近7日news, n=6）中位：播放 317.0，完播 0.0583，AVG 16.1s → 异常: 低播放、低 AVG  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放、低 AVG

本轮 4 条，异常 3 条

## 2026-12-18 07:16 GMT 12h 判点
- 我妈寄了一床棉被（20261216-c24-quilt-3shot / c24 / 发布 2026-12-17 18:05 UTC / 13.2h）：播放 173，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c24, n=13）中位：播放 2606，完播 0.513，AVG 13.0s → 未核（采集数据过期 15.7h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  低播放、完播/AVG 未采到
- 我妈寄了二十斤腊肠（20261216-c23-sausage-3shot / c23 / 发布 2026-12-17 12:57 UTC / 18.3h）：播放 173，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日c23, n=13）中位：播放 2606，完播 0.513，AVG 13.0s → 未核（采集数据过期 15.7h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  低播放、完播/AVG 未采到
- 保鲜膜别直接盖热菜（20261213-insight-wrapfilm / insight / 发布 2026-12-17 08:33 UTC / 22.7h）：播放 2295，完播率 0.2326，AVG 7.4s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 412.5，完播 0.2105，AVG 8.7s → 未核（采集数据过期 15.7h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 爱尔兰房价一年涨 4.4%：中位价 40.3 万欧元，都柏林 50 万（20261217-news-rppi / news / 发布 2026-12-17 08:31 UTC / 22.8h）：播放 180，完播率 0，AVG 1.9s，点赞 0，评论 0，转发 0；基线（近7日news, n=6）中位：播放 317.0，完播 0.0583，AVG 16.1s → 未核（采集数据过期 15.7h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放、低 AVG

本轮 4 条，异常 0 条

## 2026-12-18 18:06 GMT 12h 判点
- 我妈寄了一床棉被（20261216-c24-quilt-3shot / c24 / 发布 2026-12-17 18:05 UTC / 24.0h）：播放 214，完播率 0.0701，AVG 7.1s，点赞 0，评论 0，转发 0；基线（近7日c24, n=13）中位：播放 2607，完播 0.513，AVG 13.0s → 异常: 低播放、低 AVG  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放、低 AVG
- 我妈寄了二十斤腊肠（20261216-c23-sausage-3shot / c23 / 发布 2026-12-17 12:57 UTC / 29.2h）：播放 260，完播率 0.1385，AVG 10.0s，点赞 0，评论 0，转发 0；基线（近7日c23, n=13）中位：播放 2607，完播 0.513，AVG 13.0s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放
- 保鲜膜别直接盖热菜（20261213-insight-wrapfilm / insight / 发布 2026-12-17 08:33 UTC / 33.6h）：播放 3144，完播率 0.4001，AVG 10.4s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 414.0，完播 0.2099，AVG 8.7s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 爱尔兰房价一年涨 4.4%：中位价 40.3 万欧元，都柏林 50 万（20261217-news-rppi / news / 发布 2026-12-17 08:31 UTC / 33.6h）：播放 207，完播率 0.0531，AVG 10.1s，点赞 0，评论 0，转发 0；基线（近7日news, n=6）中位：播放 317.0，完播 0.0583，AVG 16.1s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 4 条，异常 2 条

## 2026-12-18 20:25 GMT 12h 判点
- 热菜别等凉（20261217-insight-cc-hotpot / insight / 发布 2026-12-18 08:33 UTC / 11.9h）：播放 708，完播率 0.2218，AVG 8.4s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 457.5，完播 0.2308，AVG 8.7s → 未核（采集数据过期 3.9h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-18 20:32 GMT 12h 判点
- 热菜别等凉（20261217-insight-cc-hotpot / insight / 发布 2026-12-18 08:33 UTC / 12.0h）：播放 708，完播率 0.2218，AVG 8.4s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 457.5，完播 0.2308，AVG 8.7s → 未核（采集数据过期 4.0h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 爱尔兰高考改革放慢：数学、爱尔兰语、家政新考纲给更多时间，高阶数学加分要复审（20261217-news-seniorcycle / news / 发布 2026-12-18 08:31 UTC / 12.0h）：播放 170，完播率 0.0118，AVG 4.5s，点赞 0，评论 0，转发 0；基线（近7日news, n=7）中位：播放 272，完播 0.0531，AVG 15.1s → 未核（采集数据过期 4.0h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低 AVG

本轮 2 条，异常 0 条

## 2026-12-19 01:48 GMT 12h 判点
- 热菜别等凉（20261217-insight-cc-hotpot / insight / 发布 2026-12-18 08:33 UTC / 17.2h）：播放 717，完播率 0.2259，AVG 8.5s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 458.0，完播 0.2305，AVG 8.7s → 未核（采集数据过期 9.3h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 爱尔兰高考改革放慢：数学、爱尔兰语、家政新考纲给更多时间，高阶数学加分要复审（20261217-news-seniorcycle / news / 发布 2026-12-18 08:31 UTC / 17.3h）：播放 280，完播率 0.0107，AVG 11.1s，点赞 0，评论 0，转发 0；基线（近7日news, n=7）中位：播放 272，完播 0.0571，AVG 15.1s → 未核（采集数据过期 9.3h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 2 条，异常 0 条

## 2026-12-19 03:56 GMT 12h 判点
- 狗比我先上桌（20261216-c27-dogtable-3shot / c27 / 发布 2026-12-18 15:48 UTC / 12.1h）：播放 748，完播率 0.2473，AVG 15.2s，点赞 0，评论 0，转发 0；基线（近7日c27, n=14）中位：播放 1739.0，完播 0.476，AVG 12.0s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 1 条，异常 1 条

## 2026-12-19 03:56 GMT 12h 判点
- 狗比我先上桌（20261216-c27-dogtable-3shot / c27 / 发布 2026-12-18 15:48 UTC / 12.1h）：播放 748，完播率 0.2473，AVG 15.2s，点赞 0，评论 0，转发 0；基线（近7日c27, n=14）中位：播放 1739.0，完播 0.476，AVG 12.0s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 1 条，异常 1 条

## 2026-12-19 06:07 GMT 12h 判点
- 我一拍就够妖娆吧（20261218-dance-rabbit-mei-v15 / dance / 发布 2026-12-18 18:04 UTC / 12.1h）：播放 285，完播率 0.1333，AVG 6.4s，点赞 0，评论 0，转发 0；基线（近7日dance, n=5）中位：播放 429，完播 0.1911，AVG 9.7s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 我妈寄了十斤橘子（20261216-c25-orange-3shot / c25 / 发布 2026-12-18 18:02 UTC / 12.1h）：播放 343，完播率 0.1312，AVG 9.8s，点赞 0，评论 0，转发 0；基线（近7日c25, n=14）中位：播放 1739.0，完播 0.476，AVG 12.0s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 2 条，异常 1 条

## 2026-12-19 20:31 GMT 12h 判点
- 羽绒服别干洗（20261219-insight-down / insight / 发布 2026-12-19 08:31 UTC / 12.0h）：播放 0，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 532.0，完播 0.2233，AVG 8.2s → 未核（数据过期 2.4h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放、完播/AVG 未采到、数据缺失/无基线，不可判定

本轮 1 条，异常 0 条

## 2026-12-19 20:40 GMT 12h 判点
- 羽绒服别干洗（20261219-insight-down / insight / 发布 2026-12-19 08:31 UTC / 12.2h）：播放 244，完播率 0.1926，AVG 10.2s，点赞 0，评论 0，转发 1；基线（近7日insight, n=6）中位：播放 532.0，完播 0.2235，AVG 8.3s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 1 条，异常 1 条

## 2026-12-20 00:36 GMT 12h 判点
- 狗比我先上桌（20261216-c27-dogtable / c27 / 发布 2026-12-19 12:31 UTC / 12.1h）：播放 437，完播率 0.1922，AVG 16.1s，点赞 1，评论 0，转发 0；基线（近7日c27, n=15）中位：播放 1499，完播 0.4018，AVG 11.7s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 1 条，异常 1 条

## 2026-12-20 06:06 GMT 12h 判点
- AI 绘画接不了单的 5 个原因——我们踩过的坑（20261217-longform-03 / longform / 发布 2026-12-19 18:04 UTC / 12.0h）：播放 135，完播率 0.0222，AVG 13.9s，点赞 0，评论 0，转发 0；基线（近7日longform, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 毛衣里掉出钱（20261214-c28-sweater / c28 / 发布 2026-12-19 18:01 UTC / 12.1h）：播放 437，完播率 0.3204，AVG 9.3s，点赞 0，评论 0，转发 0；基线（近7日c28, n=15）中位：播放 1499，完播 0.4018，AVG 11.7s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 2 条，异常 1 条

## 2026-12-20 20:07 GMT 12h 判点
- 羽绒服别干洗（20261219-insight-down / insight / 发布 2026-12-19 08:31 UTC / 35.6h）：播放 249，完播率 0.1928，AVG 10.3s，点赞 0，评论 0，转发 1；基线（近7日insight, n=6）中位：播放 532.5，完播 0.2233，AVG 8.2s → 未核（数据过期 4.6h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放

本轮 1 条，异常 0 条

## 2026-12-20 20:07 GMT 12h 判点
- 电热毯别折叠着用（20261220-insight-blanket / insight / 发布 2026-12-20 08:31 UTC / 11.6h）：播放 0，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日insight, n=7）中位：播放 422，完播 0.2204，AVG 8.5s → 未核（数据过期 11.6h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放、完播/AVG 未采到、数据缺失/无基线，不可判定

本轮 1 条，异常 0 条

## 2026-12-20 20:11 GMT 12h 判点
- 电热毯别折叠着用（20261220-insight-blanket / insight / 发布 2026-12-20 08:31 UTC / 11.7h）：播放 0，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日insight, n=7）中位：播放 422，完播 0.2204，AVG 8.5s → 未核（数据过期 11.7h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放、完播/AVG 未采到、数据缺失/无基线，不可判定

本轮 1 条，异常 0 条

## 2026-12-20 20:11 GMT 12h 判点
- 羽绒服别干洗（20261219-insight-down / insight / 发布 2026-12-19 08:31 UTC / 35.7h）：播放 249，完播率 0.1928，AVG 10.3s，点赞 0，评论 0，转发 1；基线（近7日insight, n=6）中位：播放 532.5，完播 0.2233，AVG 8.2s → 未核（数据过期 4.7h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放

本轮 1 条，异常 0 条

## 2026-12-21 07:52 GMT 12h 判点
- 我妈问我快递到哪了（20261216-c26-parcel-3shot / c26 / 发布 2026-12-20 12:31 UTC / 19.4h）：播放 403，完播率 0.0993，AVG 7.7s，点赞 0，评论 0，转发 0；基线（近7日c26, n=14）中位：播放 979.5，完播 0.3664，AVG 11.5s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放
- 电热毯别折叠着用（20261220-insight-blanket / insight / 发布 2026-12-20 08:31 UTC / 23.4h）：播放 400，完播率 0.2075，AVG 8.9s，点赞 0，评论 0，转发 0；基线（近7日insight, n=7）中位：播放 423，完播 0.2199，AVG 8.5s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- AI 绘画接不了单的 5 个原因——我们踩过的坑（20261217-longform-03 / longform / 发布 2026-12-19 18:04 UTC / 37.8h）：播放 189，完播率 0.0159，AVG 10.7s，点赞 0，评论 0，转发 0；基线（近7日longform, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 毛衣里掉出钱（20261214-c28-sweater / c28 / 发布 2026-12-19 18:01 UTC / 37.9h）：播放 458，完播率 0.3253，AVG 9.3s，点赞 0，评论 0，转发 0；基线（近7日c28, n=15）中位：播放 1500，完播 0.4018，AVG 11.7s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放
- 狗比我先上桌（20261216-c27-dogtable / c27 / 发布 2026-12-19 12:31 UTC / 43.4h）：播放 461，完播率 0.2017，AVG 16.0s，点赞 1，评论 0，转发 0；基线（近7日c27, n=15）中位：播放 1500，完播 0.4018，AVG 11.7s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放
- 羽绒服别干洗（20261219-insight-down / insight / 发布 2026-12-19 08:31 UTC / 47.4h）：播放 252，完播率 0.1905，AVG 10.2s，点赞 0，评论 0，转发 1；基线（近7日insight, n=6）中位：播放 533.0，完播 0.2231，AVG 8.2s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 6 条，异常 4 条

## 2026-12-21 12:14 GMT 12h 判点
- AI 视频为什么「一眼假」——我们踩过的 5 个坑（20261217-longform-04 / longform / 发布 2026-12-20 23:45 UTC / 12.5h）：播放 138，完播率 0.0292，AVG 14.6s，点赞 0，评论 0，转发 1；基线（近7日longform, n=1）中位：播放 190，完播 0.0158，AVG 10.6s → 异常: 高完播低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  高完播低播放

本轮 1 条，异常 1 条

## 2026-12-21 12:16 GMT 12h 判点
- AI 视频为什么「一眼假」——我们踩过的 5 个坑（20261217-longform-04 / longform / 发布 2026-12-20 23:45 UTC / 12.5h）：播放 138，完播率 0.0292，AVG 14.6s，点赞 0，评论 0，转发 1；基线（近7日longform, n=1）中位：播放 190，完播 0.0158，AVG 10.6s → 异常: 高完播低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  高完播低播放

本轮 1 条，异常 1 条

## 2026-12-22 10:30 GMT 12h 判点
- 我妈的「纯过日子」哲学（20261221-insight-purelife / insight / 发布 2026-12-21 18:03 UTC / 16.4h）：播放 248，完播率 0.2298，AVG 8.1s，点赞 0，评论 0，转发 0；基线（近7日insight, n=7）中位：播放 411，完播 0.2188，AVG 8.9s → 未核（数据过期 12.7h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-22 12:08 GMT 12h 判点
- AI 视频为什么「一眼假」——我们踩过的 5 个坑（20261217-longform-04 / longform / 发布 2026-12-20 23:45 UTC / 36.4h）：播放 193，完播率 0.0363，AVG 16.2s，点赞 0，评论 0，转发 1；基线（近7日longform, n=1）中位：播放 190，完播 0.0158，AVG 10.6s → 未核（数据过期 14.3h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-22 12:09 GMT 12h 判点
- AI 视频为什么「一眼假」——我们踩过的 5 个坑（20261217-longform-04 / longform / 发布 2026-12-20 23:45 UTC / 36.4h）：播放 193，完播率 0.0363，AVG 16.2s，点赞 0，评论 0，转发 1；基线（近7日longform, n=1）中位：播放 190，完播 0.0158，AVG 10.6s → 未核（数据过期 14.3h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-22 20:35 GMT 12h 判点
- 我爸的 60 秒语音（20261222-comedy-voice / comedy / 发布 2026-12-22 08:31 UTC / 12.1h）：播放 0，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日comedy, n=14）中位：播放 459.5，完播 0.2395，AVG 10.3s → 未核（数据过期 12.1h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  低播放、完播/AVG 未采到、未核（数据缺：UNVERIFIED_SPH_DOWN）

本轮 1 条，异常 0 条

## 2026-12-23 05:22 GMT 12h 判点
- 我妈送出去的碗（翻拍条1）（20261222-remake-01 / remake / 发布 2026-12-22 12:31 UTC / 16.8h）：播放 0，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日remake, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 16.8h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  完播/AVG 未采到、未核（数据缺：UNVERIFIED_SPH_DOWN）

本轮 1 条，异常 0 条

## 2026-12-23 19:55 GMT 12h 判点
- 加湿器别只加水不洗（20261223-insight-humidifier / insight / 发布 2026-12-23 09:18 UTC / 10.6h）：播放 405，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 407.0，完播 0.2157，AVG 8.7s → 正常（完播/AVG 未采到）  [snap=NO_NEW]｜data_ok=true｜reason=NO_NEW｜match=title  完播/AVG 未采到
- 来爱尔兰的游客多了 13%，花钱却只多 2%（20261223-news-inbound-tourism / news / 发布 2026-12-23 09:17 UTC / 10.6h）：播放 174，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=3）中位：播放 325，完播 0.0611，AVG 10.5s → 异常: 低播放（完播/AVG 未采到）  [snap=NO_NEW]｜data_ok=true｜reason=NO_NEW｜match=title  低播放、完播/AVG 未采到

本轮 2 条，异常 1 条

## 2026-12-23 23:39 GMT 12h 判点
- 来爱尔兰的游客多了 13%，花钱却只多 2%（20261223-news-inbound-tourism / news / 发布 2026-12-23 09:17 UTC / 14.4h）：播放 177，完播率 0.0395，AVG 13.1s，点赞 0，评论 0，转发 0；基线（近7日news, n=3）中位：播放 325，完播 0.0611，AVG 10.5s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 1 条，异常 1 条

## 2026-12-23 23:39 GMT 12h 判点
- 加湿器别只加水不洗（20261223-insight-humidifier / insight / 发布 2026-12-23 09:18 UTC / 14.4h）：播放 406，完播率 0.234，AVG 6.8s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 407.0，完播 0.2157，AVG 8.7s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 我爸的 60 秒语音（20261222-comedy-voice / comedy / 发布 2026-12-23 09:11 UTC / 14.5h）：播放 467，完播率 0.2784，AVG 9.9s，点赞 0，评论 0，转发 0；基线（近7日comedy, n=12）中位：播放 441.5，完播 0.2091，AVG 10.2s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 我妈送出去的碗（翻拍条1）（20261222-remake-01 / remake / 发布 2026-12-23 09:13 UTC / 14.4h）：播放 256，完播率 0.0273，AVG 10.6s，点赞 1，评论 0，转发 0；基线（近7日remake, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 给爸妈家做的5处适老化，最便宜的20块（20261222-insight-aging / insight / 发布 2026-12-23 09:14 UTC / 14.4h）：播放 264，完播率 0.1023，AVG 5.7s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 407.0，完播 0.2157，AVG 8.7s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 我一蹦就够妖娆吧（20261222-dance-rabbit-mei-v16 / dance / 发布 2026-12-23 09:15 UTC / 14.4h）：播放 272，完播率 0.1176，AVG 8.7s，点赞 0，评论 0，转发 0；基线（近7日dance, n=1）中位：播放 345，完播 0.1478，AVG 6.3s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 来爱尔兰的游客多了 13%，花钱却只多 2%（20261223-news-inbound-tourism / news / 发布 2026-12-23 09:17 UTC / 14.4h）：播放 177，完播率 0.0395，AVG 13.1s，点赞 0，评论 0，转发 0；基线（近7日news, n=3）中位：播放 325，完播 0.0611，AVG 10.5s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 1 条，异常 1 条

## 2026-12-23 23:39 GMT 12h 判点
- 加湿器别只加水不洗（20261223-insight-humidifier / insight / 发布 2026-12-23 09:18 UTC / 14.4h）：播放 406，完播率 0.234，AVG 6.8s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 407.0，完播 0.2157，AVG 8.7s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 我妈送出去的碗（翻拍条1）（20261222-remake-01 / remake / 发布 2026-12-23 09:13 UTC / 14.4h）：播放 256，完播率 0.0273，AVG 10.6s，点赞 1，评论 0，转发 0；基线（近7日remake, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 给爸妈家做的5处适老化，最便宜的20块（20261222-insight-aging / insight / 发布 2026-12-23 09:14 UTC / 14.4h）：播放 264，完播率 0.1023，AVG 5.7s，点赞 0，评论 0，转发 0；基线（近7日insight, n=6）中位：播放 407.0，完播 0.2157，AVG 8.7s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 我妈的「纯过日子」哲学（20261221-insight-purelife / insight / 发布 2026-12-21 18:03 UTC / 53.6h）：播放 305，完播率 0.2459，AVG 8.4s，点赞 0，评论 0，转发 0；基线（近7日insight, n=7）中位：播放 414，完播 0.2188，AVG 8.9s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 电热毯别折叠着用（20261220-insight-blanket / insight / 发布 2026-12-20 08:31 UTC / 87.1h）：播放 404，完播率 0.2054，AVG 8.9s，点赞 0，评论 0，转发 0；基线（近7日insight, n=7）中位：播放 426，完播 0.2188，AVG 8.5s → 正常  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-23 23:39 GMT 12h 判点
- 羽绒服别干洗（20261219-insight-down / insight / 发布 2026-12-19 08:31 UTC / 111.1h）：播放 254，完播率 0.189，AVG 10.2s，点赞 0，评论 0，转发 1；基线（近7日insight, n=6）中位：播放 534.5，完播 0.2224，AVG 8.2s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放

本轮 1 条，异常 1 条

## 2026-12-24 05:53 GMT 12h 判点
- 以前的谈恋爱VS现在的谈恋爱（20261223-remake-lovevs / remake / 发布 2026-12-23 18:00 UTC / 11.9h）：播放 899，完播率 0.3571，AVG 20.5s，点赞 0，评论 0，转发 0；基线（近7日remake, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 1 条，异常 0 条


## 2026-12-25 09:25 首期 48h 复判（B#1 `20261223-news-inbound-tourism`；发布 12-23 09:17 补发 sph → 12-25 09:17 满 48h）
- 来爱尔兰的游客多了 13%，花钱却只多 2%（20261223-news-inbound-tourism / news / 发布 2026-12-23 09:17 UTC / 48.3h）：**播放 187 / 完播 3.74% / AVG 12.68s**（Pi 09:22，data_ok；审查部 09:22 共看：12h 184/3.80%/12.68 → 48h +3 播=停滞；基线 news n=3 325/6.11%/10.5）→ **异常：低播放维持（187<190=0.6×325）**；完播 3.74% <4% 且 <10% 判据；AVG 12.68 <13 不达慢热线 → **48h 不改判**；**B 周更 试跑 1/3 未达**（12-23）；B#2 12-30 改版 ≤45s = 试跑 2/3；若 12-30 未达 → 连续 2 期 → **停线 C**（审查部报 CFO）
- 归因（审查部 09:22，分段）：AVG 12.68 > 10.5 → 钩子/开头有效（48h 未再增）；完播 3.74% → 中后段流失（55s 长）；播放 187 → 冷启动/分发面窄（曝光未核）；标题/封面贡献未核
- 12h 判点迟报复盘已记；12-30 20:35 12h 判点已挂定时；48h 复判（12-31 20:30 后）待挂

## 2026-12-25 23:56 GMT 12h 判点
- 空气炸锅蛋糕（20261225-remake-egg / remake / 发布 2026-12-25 08:31 UTC / 15.4h）：播放 256，完播率 0.1289，AVG 4.6s，点赞 0，评论 0，转发 0；基线（近7日remake, n=2）中位：播放 585.5，完播 0.19，AVG 15.5s → 未核（数据过期 2.1h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放、低 AVG

本轮 1 条，异常 0 条

## 2026-12-25 23:56 GMT 12h 判点
- 颜色跳跳棋（猫版）（20261225-remake-checkers / remake / 发布 2026-12-25 14:09 UTC / 9.8h）：播放 336，完播率 0.2232，AVG 7.4s，点赞 0，评论 0，转发 0；基线（近7日remake, n=2）中位：播放 585.5，完播 0.19，AVG 15.5s → 未核（数据过期 2.1h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放、低 AVG

本轮 1 条，异常 0 条

## 2026-12-25 23:56 GMT 12h 判点
- 等我长大了（20261228-remake-growup / remake / 发布 2026-12-25 18:00 UTC / 5.9h）：播放 122，完播率 0.0328，AVG 10.2s，点赞 0，评论 0，转发 0；基线（近7日remake, n=2）中位：播放 585.5，完播 0.19，AVG 15.5s → 未核（数据过期 2.1h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放

本轮 1 条，异常 0 条

## 2026-12-25 23:56 GMT 12h 判点
- 以前的谈恋爱VS现在的谈恋爱（20261223-remake-lovevs / remake / 发布 2026-12-23 18:00 UTC / 53.9h）：播放 912，完播率 0.3531，AVG 20.4s，点赞 0，评论 0，转发 0；基线（近7日remake, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 2.1h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title

本轮 1 条，异常 0 条

## 2026-12-25 23:56 GMT 12h 判点
- 来爱尔兰的游客多了 13%，花钱却只多 2%（20261223-news-inbound-tourism / news / 发布 2026-12-23 09:17 UTC / 62.7h）：播放 189，完播率 0.037，AVG 12.6s，点赞 0，评论 0，转发 0；基线（近7日news, n=3）中位：播放 325，完播 0.0611，AVG 10.5s → 未核（数据过期 2.1h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title  低播放

本轮 1 条，异常 0 条

## 2026-12-27 00:16 GMT 12h 判点
- 猫 15s·金句版（20261226-remake-cat15 / remake / 发布 2026-12-26 12:30 UTC / 11.8h）：播放 0，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日remake, n=5）中位：播放 302，完播 0.1258，AVG 10.6s → 未核（数据过期 11.7h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  低播放、完播/AVG 未采到、未核（数据缺：UNVERIFIED_SPH_DOWN）

本轮 1 条，异常 0 条


## 2026-12-30 20:35 GMT 12h 判点（B#2 A/B：`20261230-news-b2-A` / `-B`；12-30 08:30 同批同池；均 partial：dy+xhs）
- **A 租房的人注意：抵税只多 150 欧**（20261230-news-b2-A / news / 发布 2026-12-30 08:31 UTC / 12.1h）：播放 0，完播率 None，AVG None，点赞 0，评论 0，转发 0；基线（近7日 news, n=1）中位：播放 190 / 完播 0.0368 / AVG 12.6s → **未核（数据过期 12.1h，本轮没采到新数；不能据此判正常/异常）** [snap=UNVERIFIED_SPH_DOWN｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN]
- **B 1 月 1 日起，租房抵税 1,150 欧**（20261230-news-b2-B / news / 发布 2026-12-30 08:32 UTC / 12.0h）：播放 0，完播率 None，AVG None → 同上 **未核** [snap=UNVERIFIED_SPH_DOWN]
- **判定**：sph 300342 未恢复（16:38 仍 AUTH_FAIL）→ sph 无数据；dy/xhs 亦未采到（Pi views=0、updated_at=发布时点）→ **12h 未核；不判正常/异常、不判达/未达**；**A/B 同 final 同 sha（d0afdf211432）、同平台集（dy+xhs）、同批（dy 08:30:58 / 08:32:32）→ 缺 sph 对 A/B 对称，恢复后可比**
- **补核**：sph 恢复并补发（`publish_all.py --slot 1/2 --platforms sph`）后，按「发布时点 +12h/48h」补核；**48h 复判 12-31 20:35**
- **停线 C**：B#1 12-23 已未达（177/3.95%/13.1s；48h 187/3.74%/12.68s 未改判）；**B#2 因 12h 未核 → 暂不判达/未达 → 停线 C 判定顺延至可核数据（48h 或 sph 恢复后补核）**；任一变体达 → 试跑 3/3（01-06）；归因待数据（变量=标题 A/B；片长 55→≤45s/3 数据点/0–1s 反差卡为共同改动）；不判内容失败（n=1）；分发未核

## 2026-12-31 20:01 GMT 12h 判点
- 季可 集2《出门》（3D 漫剧 40s 8 镜）（20261230-remake-jike-ep2 / remake / 发布 2026-12-31 13:13 UTC / 6.8h）：播放 125，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日remake, n=5）中位：播放 316，完播 0.1258，AVG 7.8s → 未核（数据过期 4.5h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  低播放、完播/AVG 未采到
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 6.8h）：播放 149，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 4.5h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  完播/AVG 未采到
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 6.8h）：播放 206，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 4.5h，本轮没采到新数；不能据此判正常/异常）  [snap=UNVERIFIED_SPH_DOWN]｜data_ok=false｜reason=UNVERIFIED_SPH_DOWN｜match=title  完播/AVG 未采到

本轮 3 条，异常 0 条


## 2026-12-31 20:35 GMT B#2 48h 复判（A/B；原发 12-30 08:30 dy+xhs → sph 补发 A 12-31 13:10:56 / B 13:12:07 → 以补发时点计 12h 满 01-01 01:10、48h 满 01-02 13:10）
- **A 租房的人注意：抵税只多 150 欧**（20261230-news-b2-A）：播放 **206**，完播 None，AVG None（Pi 15:34；补发后 ~7.2h）；点赞 0/评论 0/转发 0
- **B 1 月 1 日起，租房抵税 1,150 欧**（20261230-news-b2-B）：播放 **149**，完播 None，AVG None（同上）；点赞 0/评论 0/转发 0
- **判定**：完播/AVG **未采到** → **未核**（不判达/未达、不判异常、不判内容失败 n=1）；可核部分：**A/B 播放均 <450**（450 线未达）；A 206 vs B 149（**A +38%**）；A 206 >190、B 149 <190（基线 n=0/未核 → 不据低播判）；**48h 慢热线（≥4% 或 AVG ≥13s）无法判**（完播/AVG 缺）
- **A/B 结论（初步，仅播放）**：**A（反差+「租房的人注意」钩）播放优于 B（数字直给）约 +38%**；两变体同 final 同 sha、dy+xhs 08:30 同批、sph 13:10/13:12 同批 → 可比；变量=标题/短标题；片长 55→≤45s + 3 数据点 + 0–1s 反差卡为共同改动（归因不混报）
- **停线 C**：B#1 未达已记；**B#2 完播未采 → 仍不判停线**；**补核点：01-01 09:00 后（补发+12h）→ 01-02 13:30 后（补发+48h）**；若补核后 A/B 均未达（完播<10% 且 播放<450）→ 连续 2 期 → 停线 C（审查部报 CFO）；任一变体达 → 试跑 3/3（01-06）
- 说明：sph 11:38 恢复（login-recovered）；12-31 13:10/13:12 补发成功（clipKey A 15088779055285800159 / B 15088779621251026138）；12-30 队列 s1/s2 published_partial→sph 已补；dy/xhs 48h 完播仍缺（采集项）

## 2026-12-31 20:37 GMT 12h 判点
- 季可 集2《出门》（3D 漫剧 40s 8 镜）（20261230-remake-jike-ep2 / remake / 发布 2026-12-31 13:13 UTC / 7.4h）：播放 125，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日remake, n=5）中位：播放 316，完播 0.1258，AVG 7.8s → 未核（数据过期 5.0h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  低播放、完播/AVG 未采到
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 7.4h）：播放 149，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 5.0h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  完播/AVG 未采到
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 7.4h）：播放 206，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 5.0h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  完播/AVG 未采到

本轮 3 条，异常 0 条

## 2026-12-31 20:45 GMT 12h 判点
- 季可 集2《出门》（3D 漫剧 40s 8 镜）（20261230-remake-jike-ep2 / remake / 发布 2026-12-31 13:13 UTC / 7.5h）：播放 125，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日remake, n=5）中位：播放 316，完播 0.1258，AVG 7.8s → 未核（数据过期 5.2h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  低播放、完播/AVG 未采到
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 7.6h）：播放 149，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 5.2h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  完播/AVG 未采到
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 7.6h）：播放 206，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 5.2h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  完播/AVG 未采到

本轮 3 条，异常 0 条

## 2026-12-31 20:51 GMT 12h 判点
- 季可 集2《出门》（3D 漫剧 40s 8 镜）（20261230-remake-jike-ep2 / remake / 发布 2026-12-31 13:13 UTC / 7.6h）：播放 125，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日remake, n=5）中位：播放 316，完播 0.1258，AVG 7.8s → 未核（数据过期 5.3h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  低播放、完播/AVG 未采到
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 7.7h）：播放 149，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 5.3h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  完播/AVG 未采到
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 7.7h）：播放 206，完播率 None，AVG Nones，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 5.3h，本轮没采到新数；不能据此判正常/异常）  [snap=NO_NEW]｜data_ok=false｜reason=NO_NEW｜match=title  完播/AVG 未采到

本轮 3 条，异常 0 条

## 2026-12-31 20:52 GMT 12h 判点
- 季可 集2《出门》（3D 漫剧 40s 8 镜）（20261230-remake-jike-ep2 / remake / 发布 2026-12-31 13:13 UTC / 7.6h）：播放 155，完播率 0.0129，AVG 7.4s，点赞 0，评论 0，转发 0；基线（近7日remake, n=6）中位：播放 259.0，完播 0.1292，AVG 6.2s → 异常: 低播放  [snap=OK]｜data_ok=true｜reason=OK｜match=title  低播放
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 7.7h）：播放 235，完播率 0.017，AVG 8.7s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 7.7h）：播放 238，完播率 0.0544，AVG 15.2s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 3 条，异常 1 条

## 2026-12-31 23:11 GMT 12h 判点
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 10.0h）：播放 237，完播率 0.017，AVG 8.7s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 10.0h）：播放 238，完播率 0.0544，AVG 15.2s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 2 条，异常 0 条

## 2027-01-01 08:55 GMT 12h 判点
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 19.7h）：播放 246，完播率 0.0163，AVG 8.6s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 19.7h）：播放 242，完播率 0.0535，AVG 15.0s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 2 条，异常 0 条

## 2027-01-01 09:00 GMT 12h 判点
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 19.8h）：播放 246，完播率 0.0163，AVG 8.6s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 19.8h）：播放 242，完播率 0.0535，AVG 15.0s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 不可判定（数据缺失/无同类基线）  [snap=OK]｜data_ok=true｜reason=OK｜match=title

本轮 2 条，异常 0 条


## 2027-01-01 09:00 GMT 补核 B#2 A/B（补发基准：sph 补发 A 12-31 13:10:56 / B 13:12:07 → 12h 满 01-01 01:10；补核时 19.8h；**完播已采到**）
- **A 租房的人注意：抵税只多 150 欧**（20261230-news-b2-A）：播放 **242**，**完播 5.35%**，AVG **15.0s**，点赞 0/评论 0/转发 0；snap=OK data_ok=true；基线（近7日 news, n=0）无同类 → 不可判定（缺基线）
- **B 1 月 1 日起，租房抵税 1,150 欧**（20261230-news-b2-B）：播放 **246**，**完播 1.63%**，AVG **8.6s**；snap=OK data_ok=true；基线 n=0
- **判定（严格验收；慢热不改判）**：**A 未达**（完播 5.35% <10%；12h 播放 242 <450）；**B 未达**（完播 1.63%；播放 246）；**A AVG 15.03 ≥13s 不改判**；低播异常：242/246 ≥190 → **解除**；**首格点未采**（仅「完播 ≥10%」分支需要；已注）
- **停线 C 确认**：B#1（12-23）未达 + B#2（12-30，A/B 均未达）= **连续 2 期未达 → 停线 C**（审查部据此正式报 CFO/鸣总）；**试跑 3/3（01-06）停；B#3 取消；01-06 s1 空 + 报备**
- **A/B 归因（已完整）**：**A（反差+「租房的人注意」钩）完播 5.35% vs B（数字直给）1.63%（A 3.3×）+ AVG 15.03 vs 8.64（+74%）；点击持平（242 vs 246）** → 反差标题赢在留存/完播；片长 55.3→39.0s + 3 数据点 + 0–1s 反差卡为共同改（不混报）
- 01-02 13:30 48h 补核（记录用，不改停线判）照挂

## 2027-01-01 13:28 GMT 12h 判点
- 1 月 1 日起，租房抵税 1,150 欧（20261230-news-b2-B / news / 发布 2026-12-31 13:12 UTC / 24.3h）：播放 246，完播率 0.0163，AVG 8.6s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 4.9h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title
- 租房的人注意：抵税只多 150 欧（20261230-news-b2-A / news / 发布 2026-12-31 13:10 UTC / 24.3h）：播放 242，完播率 0.0535，AVG 15.0s，点赞 0，评论 0，转发 0；基线（近7日news, n=0）中位：播放 None，完播 None，AVG Nones → 未核（数据过期 4.9h，本轮没采到新数；不能据此判正常/异常）  [snap=OK]｜data_ok=false｜reason=OK｜match=title

本轮 2 条，异常 0 条
