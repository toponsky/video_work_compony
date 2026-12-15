/* xhs publisher —— 单条视频发布状态机（ego lite）
 * 由 runner.py 调用：ego-browser nodejs < publish.js
 * 输入：state/job.json {file,title,body,timeout_min,dry_run,shots_dir}
 * 输出：最后一行 XHS_RESULT:{json}
 */

(async () => {
const fs = await import("node:fs/promises");

const ROOT = "/Users/yimingliu/Documents/deepseek-harness/default-workspace/xhs-flow";
const job = JSON.parse(await fs.readFile(`${ROOT}/state/job.json`, "utf8"));
const SHOTS = job.shots_dir || `${ROOT}/state/shots`;
await fs.mkdir(SHOTS, { recursive: true });

const out = { ok: false, stage: "init", at: new Date().toISOString() };
const t0 = Date.now();
// 2026-12-15 实测：小红书标题按 UTF-16 码元计 0.5（ASCII）/1（中文·全角·emoji 每码元），向上取整；
// 上限 20（20/20 灰、21/20 红）。超限点「发布」只弹「标题最多输入20字哦~」不提交。
const TITLE_LIMIT = 20;
const titleUnits = (s) => {
  let n = 0;
  for (let i = 0; i < String(s || "").length; i++) n += String(s).charCodeAt(i) < 128 ? 0.5 : 1;
  return Math.ceil(n);
};
const log = (...a) => console.log(`[${((Date.now() - t0) / 1000).toFixed(0)}s]`, ...a);
const finish = (patch = {}) => {
  Object.assign(out, patch, { elapsed_sec: Math.round((Date.now() - t0) / 1000) });
  console.log("XHS_RESULT:" + JSON.stringify(out));
};
const shot = async (page, name) => {
  try { return await page.screenshot({ path: `${SHOTS}/${name}.png` }); } catch { return null; }
};

const task = await taskSpace("xhs-publish-v2");
// 清理历史遗留页面，保证每次只有一张干净页面
for (const p of await task.pages()) {
  if (p.label !== "p1") { try { await p.close(); } catch {} }
}
const page = task.page("p1");
  await page.cdp("Browser.grantPermissions", { permissions: ["geolocation"], origin: "https://creator.rednote.com" }).catch(()=>{});
  await page.cdp("Browser.grantPermissions", { permissions: ["geolocation"], origin: "https://www.rednote.com" }).catch(()=>{});

try {
  out.stage = "open";
  let ready = false;
  for (let attempt = 0; attempt < 3 && !ready; attempt++) {
    if (attempt) { log("retry opening publish page"); await page.waitForTimeout(3000); }
    try {
      await page.goto("https://creator.rednote.com/publish/publish?from=menu&target=video", { waitUntil: "domcontentloaded", timeout: 60000 });
      for (let i = 0; i < 15; i++) {
        await new Promise((r) => setTimeout(r, 1000));
        const st = await page.evaluate(() => ({
          up: !!document.querySelector("input.upload-input"),
          login: /^\s*登录\s*$/.test((document.body.innerText || "").trim().split("\n").pop() || ""),
        }));
        if (st.up) break;
        if (st.login) { console.log("XHS_RESULT:" + JSON.stringify({ ok: false, error: "NEED_LOGIN" })); return; }
      }
    } catch (e) { log("goto error", String(e.message).slice(0, 80)); }
    try { await page.waitForSelector("input.upload-input", { timeout: 20000, state: "attached" }); ready = true; }
    catch { log("upload input not ready, attempt", attempt + 1); }
    if (!ready) {
      const body = await page.evaluate(() => document.body.innerText).catch(() => "");
      if (/扫码登录|手机号登录|密码登录/.test(body) && !/发布笔记/.test(body)) {
        out.stage = "login"; out.error = "NOT_LOGGED_IN"; await shot(page, "not-logged-in"); finish(); return;
      }
    }
  }
  if (!ready) { out.error = "PAGE_NOT_READY"; await shot(page, "not-ready"); finish(); return; }

  out.stage = "upload";
  await page.setInputFiles("input.upload-input", job.file);
  log("file selected:", job.file);

  // 真正的就绪信号：自定义元素上的 submit-disabled / submit-loading + 上传进度消失
  const stateOf = () => page.evaluate(() => {
    const btn = document.querySelector("xhs-publish-btn");
    const txt = document.body.innerText;
    const pct = (txt.match(/上传中\s*(\d{1,3})\s*%/) || [])[1];
    return {
      pct: pct ? Number(pct) : null,
      uploading: /上传中|取消上传/.test(txt),
      disabled: btn ? btn.getAttribute("submit-disabled") : null,
      loading: btn ? btn.getAttribute("submit-loading") : null,
      hasBtn: !!btn,
      err: /视频上传失败|上传失败|转码失败/.test(txt),
      busy: /加载中/.test(txt),
    };
  });

  const deadline = Date.now() + (job.timeout_min || 45) * 60000;
  let lastPct = -1, stableSince = 0;
  while (Date.now() < deadline) {
    const s = await stateOf();
    if (s.err) { out.error = "UPLOAD_FAILED"; out.stage = "upload"; await shot(page, "upload-failed"); finish(); return; }
    if (s.pct !== null && s.pct !== lastPct) { lastPct = s.pct; log("upload", s.pct + "%"); stableSince = Date.now(); }
    if (s.hasBtn && s.disabled === "false" && s.loading === "false" && !s.uploading && s.pct === null && !s.busy) {
      if (!stableSince) stableSince = Date.now();
      if (Date.now() - stableSince > 1500) { log("ready"); break; }
    } else {
      stableSince = 0;
    }
    await page.waitForTimeout(1000);
  }

  const st = await stateOf();
  if (!(st.hasBtn && st.disabled === "false" && !st.uploading)) {
    out.stage = "upload"; out.error = "UPLOAD_TIMEOUT";
    out.state = st; await shot(page, "upload-timeout"); finish(); return;
  }

  out.stage = "fill";
  const titleSel = 'input[placeholder*="标题"]';
  const editorSel = "div.tiptap.ProseMirror";
  // 标题超上限时发布页会静默拒绝（只弹 toast）→ 先判并给可读错误，不再误报 PUBLISH_CLICK_FAILED
  const titleCount = titleUnits(job.title);
  out.title_units = titleCount;
  if (titleCount > TITLE_LIMIT) {
    out.error = "TITLE_TOO_LONG";
    out.title = job.title;
    out.title_limit = TITLE_LIMIT;
    out.hint = `小红书标题上限 ${TITLE_LIMIT}（中文/全角 1、英文/数字/空格 0.5、emoji 每码元 1，向上取整），当前 ${titleCount}；请改用 ≤${TITLE_LIMIT} 的标题（publish_platform.py 会自动适配）。`;
    log("TITLE_TOO_LONG", titleCount + "/" + TITLE_LIMIT, job.title);
    await shot(page, "title-too-long"); finish(); return;
  }
  for (let attempt = 0; attempt < 2; attempt++) {
    await page.fill(titleSel, job.title);
    await page.fill(editorSel, job.body);
    await page.waitForTimeout(600);
    const got = await page.evaluate(([ts, es]) => ({
      title: document.querySelector(ts)?.value || "",
      body: document.querySelector(es)?.innerText || "",
    }), [titleSel, editorSel]);
    if (got.title.trim() === job.title.trim() && got.body.includes(job.body.slice(0, 20))) {
      log("filled", got.title.length, got.body.length);
      break;
    }
    log("fill mismatch, retry", JSON.stringify({ title: got.title.slice(0, 20) }));
  }

  if (job.dry_run) {
    out.stage = "ready"; out.ok = true;
    await shot(page, "ready");
    finish(); return;
  }

  out.stage = "submit";
  // 关掉话题联想浮层（Escape 不够，点标题输入框让编辑器失焦）
  await page.click(titleSel).catch(() => {});
  await page.waitForTimeout(700);
  const blocked = await page.evaluate(() => {
    const e = document.elementFromPoint(955, 888);
    return e ? String(e.className) : "";
  });
  if (/item/.test(blocked)) {
    await page.keyboard.press("Escape");
    await page.waitForTimeout(400);
    await page.click(titleSel).catch(() => {});
    await page.waitForTimeout(400);
  }
  const geo = await page.evaluate(() => {
    const b = document.querySelector("xhs-publish-btn");
    if (!b) return null;
    const r = b.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height };
  });
  if (!geo) { out.error = "NO_BUTTON"; finish(); return; }

  // 2026-12-15：点击后读取表单校验 toast（如「标题最多输入20字哦~」），
  // 不再把「静默拒绝」误报成 PUBLISH_CLICK_FAILED（旧版盲等 15s ×3，日志里只有 click 坐标）。
  const feedback = new Set();
  const readFeedback = () => page.evaluate(() => {
    const sel = '[class*="toast"],[class*="Toast"],[class*="message"],[class*="Message"],[class*="error"],[class*="Error"],[role="alert"],[class*="tip"],[class*="Tip"],[class*="notice"],[class*="Notice"]';
    const cand = [...document.querySelectorAll(sel)].filter((e) => e.offsetParent !== null)
      .map((e) => (e.innerText || "").trim()).filter(Boolean);
    const lines = (document.body.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean)
      .filter((l) => /标题|最多|超过|超出|上限|不能|不可|限制|失败|错误|违规|敏感|请填写|请输入/.test(l));
    return [...new Set([...cand, ...lines])].slice(0, 8);
  }).catch(() => []);
  let titleRejected = false;

  let clicked = false;
  for (const ratio of [0.59, 0.57, 0.61]) {
    const x = geo.x + geo.w * ratio;
    const y = geo.y + geo.h / 2;
    await page.mouse.click(x, y, { label: "发布笔记" });
    log("click", Math.round(x), Math.round(y));
    // 点一次就等结果，避免连点导致重复提交
    const waitUntil = Date.now() + 15000;
    while (Date.now() < waitUntil) {
      await page.waitForTimeout(700);
      const url = await page.url();
      if (url.includes("published=true") || url.includes("/publish/success")) { clicked = true; break; }
      const s = await stateOf();
      if (s.loading === "true") { clicked = true; break; }
      if (!url.includes("/publish/publish") && !url.includes("/publish/success")) {
        log("left publish page unexpectedly:", url);
        out.error = "CLICK_MISSED"; await shot(page, "click-missed"); finish(); return;
      }
      for (const t of await readFeedback()) feedback.add(t);
      if ([...feedback].some((t) => /标题最多输入|最多输入\s*20\s*字/.test(t))) { titleRejected = true; break; }
    }
    if (clicked || titleRejected) break;
  }
  if (!clicked && titleRejected) {
    out.error = "TITLE_TOO_LONG";
    out.title = job.title; out.title_units = titleCount; out.title_limit = TITLE_LIMIT;
    out.feedback = [...feedback];
    out.hint = `发布页以标题超限拒绝（${titleCount}/${TITLE_LIMIT}）；请用 ≤${TITLE_LIMIT} 的标题重发（publish_platform.py 会自动适配）。`;
    log("TITLE_TOO_LONG (rejected at submit)", titleCount + "/" + TITLE_LIMIT, JSON.stringify(out.feedback));
    await shot(page, "title-too-long"); finish(); return;
  }
  if (!clicked && feedback.size) { out.feedback = [...feedback]; log("feedback", JSON.stringify(out.feedback)); }
  if (!clicked) {
    // 兜底：用无障碍树里的「发布」按钮 ref
    try {
      const snap = String(await page.snapshot({ scope: "full_page" }));
      const lines = snap.split("\n");
      let ref = null;
      for (let i = 0; i < lines.length - 1; i++) {
        const m = lines[i].match(/button \[ref=(\d+)\]/);
        if (m && /"发布"/.test(lines[i + 1])) ref = m[1];
      }
      if (ref) { await page.click("@" + ref); clicked = true; log("fallback ref click", ref); }
    } catch (e) { log("ref fallback failed", e.message.slice(0, 80)); }
  }
  if (!clicked) {
    out.error = "PUBLISH_CLICK_FAILED";
    out.title = job.title; out.title_units = titleCount; out.title_limit = TITLE_LIMIT;
    if (feedback.size) out.feedback = [...feedback];
    await shot(page, "no-click"); finish(); return;
  }

  out.stage = "confirm";
  let confirmed = false;
  try {
    await page.waitForFunction(() => location.href.includes("published=true") || location.href.includes("/publish/success"), undefined,
      { timeout: (job.confirm_timeout || 120) * 1000 });
    confirmed = true;
  } catch {}

  if (!confirmed) {
    await page.waitForTimeout(2000);
    const txt = await page.evaluate(() => document.body.innerText);
    out.hint = txt.replace(/\s+/g, " ").slice(0, 200);
    await shot(page, "not-confirmed");
  }

  out.url = await page.url();
  out.stage = "verify";
  // 回查「笔记管理」，标题出现即认为真的发出去了（防止 URL 判断误报）
  try {
    await page.goto("https://creator.rednote.com/new/note-manager", { waitUntil: "domcontentloaded", timeout: 60000 });
    await page.waitForTimeout(4500);
    const probe = job.title.slice(0, 8);
    const found = await page.evaluate((t) => document.body.innerText.includes(t), probe);
    out.found_in_manager = found;
    out.note_url = await page.url();
    await shot(page, "manager");
    out.ok = !!found;
    if (!found) out.error = confirmed ? "PUBLISHED_BUT_NOT_LISTED" : "UNCONFIRMED";
  } catch (e) {
    out.ok = confirmed;
    out.error = confirmed ? "" : "VERIFY_FAILED";
  }
  finish();
} catch (e) {
  out.error = "EXCEPTION";
  out.message = String(e && e.message || e).slice(0, 300);
  try { await shot(page, "exception"); } catch {}
  finish();
}
})();
