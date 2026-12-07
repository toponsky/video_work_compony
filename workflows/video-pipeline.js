// 视频生产流水线 · 6 阶段接力
// 用法：workflow 工具执行本脚本，args = { type, topic, slug, date? }
//   type: film | drama | science | news
//   topic: 选题一句话
//   slug: 中文短标题（不含空格标点）
// 说明：本脚本只编排 agent，不自带文件系统；每个 agent 自己读写工作区文件。

const TYPES = {
  film: { name: '影视解说', card: 'roles/teams/1-film.md' },
  drama: { name: '剧情翻拍', card: 'roles/teams/2-drama.md' },
  science: { name: '科普知识', card: 'roles/teams/3-science.md' },
  news: { name: '新闻事实', card: 'roles/teams/4-news.md' },
};

const type = args.type;
if (!TYPES[type]) throw new Error('type 必须是 film|drama|science|news');
if (!args.topic) throw new Error('缺少 topic');
const slug = args.slug || args.topic.slice(0, 12).replace(/[\s\/\\:*?"<>|]/g, '');
const date = args.date || new Date().toISOString().slice(0, 10).replace(/-/g, '');
const dir = `projects/${date}-${type}-${slug}`;
const t = TYPES[type];
const secs = args.seconds || 60;

const common = `你在「视频翻拍公司」工作，当前项目目录 ${dir}，内容类型：${t.name}。
开工前必读：AGENTS.md、company/00-charter.md、company/03-sop-video.md、company/04-acceptance.md、${t.card}。
规则：只通过文件交接；写文件前先读；不确定就写明「待确认」，不要编。`;

// ① 选题单
phase('立项');
const brief = await agent(`${common}

角色：市场部。给选题 "${args.topic}" 写立项单 ${dir}/00-brief.md，包含：
1. 一句话选题与目标人群
2. 为什么现在做（引用 http://192.168.178.132:8080/api/pulse 的数据，用 curl 取，注明关键词与样本量）
3. 参考案例 2 个（标题、粉丝、点赞、转发，来自 pulse）
4. 差异化角度（我们和它们不同在哪）
5. 预计时长（约 ${secs} 秒）、成本（元）、风险
6. 验收看哪个指标、达到多少算成功
用 markdown 写，300 字以内，不要空话。完成后只回一句摘要。`,
  { label: '市场部·立项', phase: '立项' });

// ② 脚本
phase('脚本');
const script = await agent(`${common}

角色：编剧。读 ${dir}/00-brief.md，写 ${dir}/01-script.md：
1. 前 3 秒钩子（逐字台词）
2. 分段时间轴（秒）与每段台词，口语化、短句
3. 结尾落点
4. 总时长控制在 ${secs} 秒左右（±20%），字数按 4 字/秒估算并标注
5. 自检：是否有一句废话？有就删掉
完成后只回一句摘要。`,
  { label: '编剧·脚本', phase: '脚本' });

// ③ 分镜
phase('分镜');
const board = await agent(`${common}

角色：分镜师。读 ${dir}/01-script.md，写 ${dir}/02-storyboard.md：
表格列：镜号 | 时长(s) | 景别 | 画面描述 | 台词/字幕 | 转场
要求：镜头总数 12–20 个；同一角色固定外观描述；避免需要复杂动作的镜头；标注哪几个镜头 AI 生成风险高。
完成后只回一句摘要。`,
  { label: '分镜师·分镜', phase: '分镜' });

// ④ 素材清单（不直接调 ComfyUI，只产出可执行清单）
phase('素材');
const assets = await agent(`${common}

角色：图片制作师 + 视频制作师。读 ${dir}/02-storyboard.md，写 ${dir}/03-assets.md：
1. 全局风格前缀（模型、画风、色调、光线、负面词），全片统一
2. 每个镜头一行：镜号 | 类型(图/图生视频) | 正向提示词(英文) | 负面提示词 | 参考图/seed | 预计耗时
3. 高风险镜头的备选方案（换构图/换景别）
4. 文件命名规范 assets/shot-01.png
目标机器：ComfyUI http://192.168.178.104:8188
完成后只回一句摘要。`,
  { label: '制作·素材清单', phase: '素材' });

// ⑤ 剪辑方案
phase('剪辑');
const edit = await agent(`${common}

角色：剪辑师。读 ${dir}/01-script.md、${dir}/02-storyboard.md、${dir}/03-assets.md，写 ${dir}/04-edit.md：
1. 时间线（镜号 → 起止秒）
2. 配音参数（语速、情绪、停顿点）
3. 字幕规范（字号、位置、断句）
4. BGM 选型与音量
5. 转场与动效
6. 封面设计（9:16，4–8 字标题）
7. 输出规格：1080×1920，≤90s，H.264
完成后只回一句摘要。`,
  { label: '剪辑·方案', phase: '剪辑' });

// ⑥ 预审
phase('审查');
const review = await agent(`${common}

角色：审查员。读 ${dir}/ 下的 00–04 全部文件，按 company/04-acceptance.md 打分，写 ${dir}/05-review.md：
1. 结论：通过 / 修改后复审 / 打回
2. 总分（满分 100）与各维度得分
3. 一票否决项检查结果
4. 必改项（最多 3 条，具体到镜号/台词）
5. 风险提示（版权/事实/平台）
只评可评的部分（此时还没有成片，画面与声音项按分镜与素材清单评估）。
你的最终回复**只输出这一行**（不要任何其他内容）：VERDICT=<通过|修改后复审|打回> SCORE=<数字>`,
  { label: '审查员·预审', phase: '审查' });

return {
  project: dir,
  type: t.name,
  topic: args.topic,
  verdict: (review.match(/VERDICT=(\S+)/) || [])[1] || '未知',
  score: Number((review.match(/SCORE=(\d+)/) || [])[1] || 0),
  files: ['00-brief.md', '01-script.md', '02-storyboard.md', '03-assets.md', '04-edit.md', '05-review.md'].map(f => `${dir}/${f}`),
};
