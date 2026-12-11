/* 视频号发布器（ego lite）
 * 输入 state/sph_job.json {file, desc, short, timeout_min}
 * 输出 XHS 风格的 SPH_RESULT:{json}
 */
(async () => {
  const fs = await import("node:fs/promises");
  const ROOT = "/Users/yimingliu/Documents/deepseek-harness/default-workspace/xhs-flow";
  const job = JSON.parse(await fs.readFile(`${ROOT}/state/sph_job.json`, "utf8"));
  const SHOTS = `${ROOT}/state/shots`;
  await fs.mkdir(SHOTS, { recursive: true });

  const out = { ok: false, stage: "init" };
  const t0 = Date.now();
  const log = (...a) => console.log(`[${((Date.now() - t0) / 1000).toFixed(0)}s]`, ...a);
  const finish = (p = {}) => {
    Object.assign(out, p, { elapsed_sec: Math.round((Date.now() - t0) / 1000) });
    console.log("SPH_RESULT:" + JSON.stringify(out));
  };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  const PROF = job.profile || null;
  const SPACE = (PROF ? "sph-pub-" + String(PROF).replace(/\s+/g, "") : "sph-pub") + "-" + Date.now();
  let task;
  try { task = await taskSpace(SPACE); }
  catch (e) { task = await taskSpace(SPACE, { profileId: PROF }); }

  const page = task.page("p1");
  const deep = (fn, arg) => (arg === undefined ? page.evaluate(fn) : page.evaluate(fn, arg));

  const texts = () => deep(() => {
    const all = [];
    const walk = (root) => { root.querySelectorAll('*').forEach(n => { all.push(n); if (n.shadowRoot) walk(n.shadowRoot); }); };
    walk(document);
    return all.filter(n => !n.children.length).map(n => (n.textContent || '').trim()).filter(Boolean);
  });

  const uploadBox = () => deep(() => {
    const all = [];
    const walk = (root) => { root.querySelectorAll('*').forEach(n => { all.push(n); if (n.shadowRoot) walk(n.shadowRoot); }); };
    walk(document);
    const hint = all.find(n => !n.children.length && /支持上传\s*8\s*小时/.test(n.textContent || ''));
    const box = hint ? hint.closest('div') : null;
    if (!box) return null;
    const r = box.getBoundingClientRect();
    if (r.width < 50) return null;
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  });

  try {
    out.stage = "open";
    await page.goto("https://channels.weixin.qq.com/platform/post/create", { waitUntil: "domcontentloaded", timeout: 60000 });

    let ready = false;
    if (/\/login/.test(await page.url())) {
      out.error = "NEED_LOGIN";
      await page.screenshot({ path: `${SHOTS}/sph-need-login.png` });
      finish();
      return;
    }
    for (let i = 0; i < 90; i++) {
      await sleep(1000);
      const t = await texts();
      if (t.some((x) => /支持上传\s*8\s*小时/.test(x))) { ready = true; break; }
    }
    if (!ready) { out.error = "PAGE_NOT_READY"; await page.screenshot({ path: `${SHOTS}/sph-not-ready.png` }); finish(); return; }
    log("form ready");

    out.stage = "upload";
    const fcP = page.waitForFileChooser({ timeout: 20000 }).catch(() => null);
    const box = await uploadBox();
    log("upload box", JSON.stringify(box));
    await page.mouse.click(box.x, box.y, { label: "选择视频" });
    const fc = await fcP;
    if (!fc) { out.error = "NO_FILE_CHOOSER"; finish(); return; }
    await fc.setFiles(job.file);
    log("file set");

    const deadline = Date.now() + (job.timeout_min || 30) * 60000;
    let done = false;
    while (Date.now() < deadline) {
      await sleep(5000);
      const t = await texts();
      const uploading = t.includes("取消上传");
      const hasDelete = t.includes("删除");
      const pct = t.find((x) => /^\d{1,3}%$/.test(x));
      if (pct) log("upload", pct);
      if (hasDelete && !uploading) { done = true; break; }
    }
    if (!done) { out.error = "UPLOAD_TIMEOUT"; await page.screenshot({ path: `${SHOTS}/sph-upload-timeout.png` }); finish(); return; }
    log("upload done");

    out.stage = "fill";
    const descBox = await deep(() => {
      const all = [];
      const walk = (root) => { root.querySelectorAll('*').forEach(n => { all.push(n); if (n.shadowRoot) walk(n.shadowRoot); }); };
      walk(document);
      const cand =
        all.find(n => (n.getAttribute && (n.getAttribute('data-placeholder') || '').includes('添加描述'))) ||
        all.find(n => n.tagName === 'TEXTAREA' && /描述/.test(n.placeholder || '')) ||
        all.find(n => !n.children.length && (n.textContent || '').trim() === '添加描述');
      if (!cand) return null;
      const r = cand.getBoundingClientRect();
      if (r.width < 20 || r.height < 10) return null;
      return { x: r.x + Math.min(40, r.width / 2), y: r.y + Math.min(20, r.height / 2) };
    }) || { x: 1200, y: 400 };
    if (!descBox) { out.error = "NO_DESC_BOX"; finish(); return; }
    await page.mouse.click(descBox.x, descBox.y, { label: "描述" });
    await sleep(600);
    await page.keyboard.insertText(job.desc);
    await sleep(600);
    let shortOk = await page.fill('input[placeholder*="短标题"]', job.short).then(() => true).catch(() => false);
    if (!shortOk) {
      const pos = await deep(() => {
        const all = [];
        const walk = (root) => { root.querySelectorAll('*').forEach(n => { all.push(n); if (n.shadowRoot) walk(n.shadowRoot); }); };
        walk(document);
        const lab = all.find(n => !n.children.length && (n.textContent || '').trim() === '短标题');
        if (!lab) return null;
        const r = lab.getBoundingClientRect();
        return { x: r.right + 240, y: r.y + r.height / 2 };
      });
      if (pos) {
        await page.mouse.click(pos.x, pos.y, { label: "短标题" });
        await sleep(400);
        await page.keyboard.insertText(job.short);
        shortOk = true;
      }
    }
    log("short filled:", shortOk);
    await sleep(500);
    const filled = await deep(() => {
      const s = document.querySelector('input[placeholder*="短标题"]');
      return s ? s.value : null;
    });
    log("short title:", filled);

    out.stage = "submit";
    // 封面生成完成前「发表」是 disabled，点一次没反应；先等 12s，未跳转就再点，最多 3 次
    await sleep(12000);
    let url = "";
    let redirected = false;
    for (let attempt = 0; attempt < 3 && !redirected; attempt++) {
      await page.click('loc=role:button[name="发表"]', { label: "发表" });
      for (let i = 0; i < 20; i++) {
        await sleep(1500);
        url = await page.url();
        if (/\/post\/list/.test(url)) { redirected = true; break; }
      }
      if (!redirected) { log("submit retry", attempt + 1); await sleep(5000); }
    }

    out.stage = "verify";
    if (!url) url = await page.url();
    out.url = url;
    if (!/\/post\/list/.test(url)) {
      out.error = "NOT_SUBMITTED";
      await page.screenshot({ path: `${SHOTS}/sph-not-submitted.png` });
      finish();
      return;
    }
    let listed = false;
    for (let i = 0; i < 20; i++) {
      await sleep(1500);
      const t = await texts();
      if (t.some((x) => x.includes(job.desc.slice(0, 12)))) { listed = true; break; }
    }
    out.ok = listed;
    if (!listed) out.error = "NOT_LISTED";
    await page.screenshot({ path: `${SHOTS}/sph-verify.png` });
    finish();
  } catch (e) {
    out.error = "EXCEPTION";
    out.message = String((e && e.message) || e).slice(0, 300);
    try { await page.screenshot({ path: `${SHOTS}/sph-exception.png` }); } catch {}
    finish();
  } finally {
    // 收尾关 space（CFO 2026-12-10：发布不留 tab；成功/失败都走这里）
    try { await completeTaskSpace(task.id ?? task.taskId ?? SPACE, { keep: false }); } catch (e) {}
  }
})();
