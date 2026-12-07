# 漫剧生产工作台（Web Workbench）

把「跟我聊天 → 我手工拼 payload」的漫剧生产固化成网页工作台。**定位：审核台 + 执行层**（看结果、通过/打回、改提示词、重跑、管资产）；创意（剧本、角色设计、改需求）仍在聊天里做。不追求「一键出片」——生成是概率性的，人工审核不可省。

## 代码位置与启动

```
/home/pi5/cartoon_studio/
├── app.py          FastAPI 路由（页面 + /api/*）
├── db.py           SQLite schema + 访问函数
├── auth.py         bcrypt + 服务端会话表 + Cookie
├── comfy.py        ComfyUI 提交/轮询/取回/上传
├── agent.py        调用 Hermes 本体做提示词/分镜
├── templates/      base/login/projects/episodes/episode/shot/review/admin_users
├── static/style.css
└── data/studio.db
```

```bash
cd /home/pi5/cartoon_studio && . .venv/bin/activate
uv venv .venv && uv pip install fastapi "uvicorn[standard]" jinja2 python-multipart bcrypt httpx
python3 -m uvicorn app:app --host 0.0.0.0 --port 8899
```

启动用 `terminal(background=true)`，不要写 `nohup ... &`（前台工具调用会拒）。局域网访问 `http://<Pi-IP>:8899`，手机可直接用（模板 + CSS 移动优先）。

## 数据模型（这就是「流程公式化」的实体）

```
users(id, username, password_hash, role[admin|editor|viewer]) 
sessions(token, user_id, expires_at)          -- 服务端会话，HttpOnly cookie
projects(id, name, root_path)                 -- root_path 指向 epXX 所在目录
episodes(id, project_id, name[ep01], title, script)
shots(id, episode_id, name[s01], order_index, dialogue,
      prompt_source, prompt_video, status[draft|pending|approved|rejected], note)
assets(id, shot_id, kind[source|video|sr], version, file_path,
       prompt_used, params_json, status[pending|approved|rejected],
       reviewed_by, review_note)
```

三条不可省的机制：
1. **版本链**：每次重跑 `version = MAX(version)+1`，永不覆盖。UI 按版本列出，可对比、可回退、保留 `prompt_used`。
2. **审核队列**：`pending` 资产跨集聚合（JOIN shots→episodes→projects），顶栏徽章显示数量——手机上逐条过。
3. **流水线阶段**：剧本 → 分镜 → 源图 → 视频 → 超分 → 成片，按「该镜有 approved 资产」算完成度，页面顶部一条横条展示 `n/total`。

## 审核闭环（用户指定的核心流程）🌟

用户原话："注意 审批，修改，重新审批，修改，直到修改被接受的程序"。工作台的核心不是一键出片，是这条循环：

1. **审核**：每个版本单独 ✓通过 / ✗打回（打回必须填原因）。
2. **打回即跳转**：打回后 303 到 `/shots/{id}?rejected=1`，直接进入修改状态，不留在队列页。
3. **原因常驻**：镜头页顶部红色「打回原因」区，列出所有 rejected 资产的 `kind + vN + review_note`（从 assets 查，跨轮不丢）。
4. **一键带入**：每条原因旁「加进提示词」，把 `【修改要求】<原因>` 追加到提示词 textarea（优先源图框）。
5. **重提**：保存提示词 → 提交生成 → 新版本 v(N+1) 自动 pending 重回待审队列。
6. **循环直到通过**：通过的版本绿色标记锁定，拼片只用 approved。

实现要点：`review` 路由打回时**同步 shots.status/note**（源图打回也要同步，不能只在 video 类型上做）；通过时仅当审核的是该 kind 的最新版本才把镜头标 approved。

## 重跑：模板 patch + 提交（三个必踩坑）🌟

`POST /shots/{id}/rerun`（kind=source|video）：
1. 取模板：用户填相对路径，或自动在 `<root>/<ep>/workflows/` 里 glob `*h3*|*video*` / `*qwen*|*source*`。
2. **解包**：模板常套一层 `{"prompt": {...}}`（UI Export API 的产物）→ `payload = raw["prompt"] if isinstance(raw.get("prompt"), dict) else raw`。不解包 = 改的是外壳 = 静默无效。
3. **替换 prompt 必须继承 class_type**：`class_type` 在节点 dict 上，`prompt` 在它的 `inputs` 里（再下一层 dict 没有 class_type）。递归时把父级 class_type 传给子层，**只有文本节点**（`TextEncode*` / `MiniMaxH3*` / `CLIPTextEncode`）的 `prompt`/`text` 才替换；**跳过 negative 节点和负向文案**（值里含 blurry/low quality/watermark 的不动）。按「长度>10 的字符串」无脑替换：① 文本节点根本认不出来（结果出模板原场景），② 负向提示词被覆盖成正向。
4. **随机化 seed**：`KSampler.seed` / `RandomNoise.noise_seed` 每次换新值；固定 seed + 相同 payload = ComfyUI 节点缓存命中，秒回同一张图。
5. **绑定输入图**：视频模板把该镜最新 approved（否则最新）source 经 `POST /upload/image` 传进 input/，再改**所有** `LoadImage` 节点的 `image`（模板可能不止一个）；源图模板按用户填的 ref1/ref2/ref3 顺序上传并分配。
6. **改 filename_prefix**：SaveImage / SaveVideo / VHS_VideoCombine 统一改成 `studio/<ep>/<shot>_<ts>`，否则产物落进模板原目录，扫描取回时对不上账。
7. `comfy.submit()`：直连 `POST /prompt`（`{"prompt": payload}`）；直连失败回退 `scp payload` + `ssh ... cmd /c curl`。
8. 后台线程 `comfy.wait()` 轮询 history；队列空且 >120s 无结果 → 判定任务被崩溃吞掉并报错（对应 skill 主文的稳健等待模式）。
9. `collect_outputs()` 提取 images/gifs/videos → `fetch_file()`（直连 `/view`，失败走 scp）落盘到 `epXX/video|source/` → `add_asset(status=pending)`。

**验收（必做）**：`GET /history` 读回该 prompt_id 的文本节点 prompt，确认是新提示词（文件名/时间戳不算证据）；产出图用 md5 + numpy 像素差对比——平均差 0.00 且 RGB 均值一致到 0.1 = 同一张图 = 缓存命中或替换失败。串行提交再验证：并发提交相同 payload 会互相命中缓存。

## Agent 辅助（关键：怎么调 Hermes）

```python
subprocess.run(["/home/pi5/.local/bin/hermes", "chat", "-q", prompt,
                "--oneshot", "--format", "stream-json", "--max-turns", "3"],
               capture_output=True, text=True, timeout=240, cwd="/home/pi5")
# 逐行 json.loads，取最后一个 {"type":"result", ...} 的 text 字段
```

- 3–10 秒返回，比 `hermes serve` JSON-RPC 简单得多，够用。
- **必须清洗输出**：agent 会先写一段解释再给正文。源图提示词从第一个 `图像3的` 截断；视频提示词从 `Pixar-style`/`3D animation` 截断；再剥 markdown 代码块。不清洗会把「我先说明一下…」写进 ComfyUI prompt。
- 系统提示词里**直接抄本 skill 的硬规则**（三参考结构、腰背挺直、远景/近景、显式否定杂物、三句保持收尾）——agent 不知道 skill 内容，不写就会输出泛泛的提示词。
- 分镜拆解要求 agent 只输出 JSON 数组（`name/dialogue/scene/duration`），本地用 `re.search(r"\[.*\]")` 容错截取，解析失败明确报错而不是静默。
- 前端「AI 生成」按钮用 `fetch('/api/agent/prompt', FormData)`，按钮切「思考中…」防连点；生成后只填入 textarea，**不自动保存**（用户还要改，保存是显式动作）。

## 认证与权限

- bcrypt 哈希 + `sessions` 表 + `HttpOnly; SameSite=Lax` cookie（14 天）。
- 三角色：admin（用户管理 + 全权限）、editor（审核/重跑/改提示词）、viewer（只读，给家人看片）。
- **不开放注册**：admin 页面创建账号、改角色、重置密码。
- 首次启动自动建 `admin/admin123`，启动日志打印「请尽快修改密码」。
- 每个写操作路由都 `auth.require_role(request, ("admin","editor"))`；模板里也用 `user.role in (...)` 隐藏按钮，但**服务端必须再校验**（隐藏按钮不是权限）。

## 静态媒体服务

`/media?path=<绝对路径>` → `FileResponse`。**必须限制在允许根目录内**：`Path(p).resolve()` 后逐个 `relative_to(root)` 校验（项目根 + scratch 根），否则是任意文件读取漏洞。

## 坑（实测）

- **sqlite3.Row 在 Jinja 里不能 `.get()`**：模板渲染前统一 `dict(row)`；`row["col"]` 在 Python 侧可以，但 Jinja 里 `.get()`/缺键会炸。
- **不要用 `{% if r.assets.video %}` 后再取 `.version` 时以为是 dict**——给 `rows` 传的每个 asset 都先 `dict()` 化。
- **前端表单按钮提交后可能被连点**：`onsubmit` 里 disable 提交按钮（重跑一次就是 10-20 分钟 GPU）。
- **长任务不要同步阻塞请求**：H3 一轮 10-20 分钟，必须后台线程 + 页面回跳带 `?submitted=1` 提示。
- **中文/CSS 不要塞进 `-c` 单行**：写文件再执行；`write_file` 支持中文。
- 模板 `episode.html` 里给视频缩略图加 `#t=0.3`（`src="...mp4#t=0.3"` + `preload=metadata`），移动端才能出首帧而不是黑块。
- **取当前用户用 `u["user_id"]`，不是 `u["id"]`** 🌟 — `db.get_session()` 返回的是 sessions 表 JOIN users 的行：主键是 `user_id`，**sessions 表没有 `id` 列**。写操作里写 `u["id"]` 直接 `IndexError: No item with that key` → 页面 500（审核/打回最先踩）。`u["role"]`、`u["username"]` 可用。
- **改完代码必须重启 uvicorn**（没开 `--reload`）：否则页面还是旧模板旧路由，「改了没生效」先看进程启动时间而不是重改代码。
- **重启会丢掉正在等结果的生成任务**：wait 循环活在该轮的后台线程里，重启后 ComfyUI 队列照样跑完，但不会自动下载入库——要么等它完成再重启，要么重启后用「导入资产」补登记。
- **提交按钮与进度提示**：H3 一轮 10-20 分钟，重跑只回 `?submitted=1` 提示、资产在完成后才出现在版本列表——不要为此轮询阻塞请求。

## 后续可加（按用户优先级）

1. ~~**导入现有资产**~~ **已实现**：`POST /episodes/{id}/import` 扫描 `<root>/<ep>/{video,source,video/sr}`，文件名含镜头名（`_s01.` / `_s01_` / `s01.`）即登记；已存在的路径跳过，`version=MAX+1`、`status=pending`、`params_json` 记 `{"imported":true}`。
2. systemd 用户服务（`ExecStart=...uvicorn...`，`systemctl --user enable --now`）——注意本机 Hermes 的 user service 曾经是 disabled 状态，建新服务后同样要 `--user is-enabled` 确认，见 hermes-agent/服务自启相关经验。
3. 审核通过后自动拼片/超分队列。
