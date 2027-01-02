(() => {
 "use strict";
 const PAGE_SIZE = 48;
 const CATEGORY_ORDER = [
  "panels",
  "commands",
  "integrations",
  "themes",
  "terminal-themes",
  "keybindings",
  "languages",
  "language-packs",
  "icons",
  "vm-recipes",
  "games",
 ];
 const EXECUTION_ORDER = [
  "data",
  "declarative",
  "sandboxed-ui",
  "trusted-worker",
 ];
 const CATEGORY_GRADIENTS = {
  panels: "linear-gradient(135deg, #1e3a8a 0%, #0f766e 100%)",
  commands: "linear-gradient(135deg, #0c4a6e 0%, #3730a3 100%)",
  integrations: "linear-gradient(135deg, #312e81 0%, #6d28d9 100%)",
  themes: "linear-gradient(135deg, #701a75 0%, #1d4ed8 100%)",
  "terminal-themes": "linear-gradient(135deg, #064e3b 0%, #1e293b 100%)",
  keybindings: "linear-gradient(135deg, #1e293b 0%, #0369a1 100%)",
  languages: "linear-gradient(135deg, #7c2d12 0%, #9a3412 100%)",
  "language-packs": "linear-gradient(135deg, #065f46 0%, #0e7490 100%)",
  icons: "linear-gradient(135deg, #4c1d95 0%, #be185d 100%)",
  "vm-recipes": "linear-gradient(135deg, #1f2937 0%, #4338ca 100%)",
  games: "linear-gradient(135deg, #881337 0%, #6d28d9 100%)",
  default: "linear-gradient(135deg, #1e293b 0%, #0f172a 100%)",
 };
 const I18N = {
  zh: {
   pageTitle: "Orca 社区插件市场 · 轻量镜像",
   brandTitle: "Orca 社区插件市场",
   langSwitch: "EN",
   heroEyebrow: "与上游 Orca 社区插件目录每 6 小时自动同步",
   heroHeading: "探索全部 Orca 社区插件",
   heroSubtitle:
    "100% 兼容 Orca Catalog v2 的极速轻量镜像：全量 WebP 压缩瘦身 87%+，支持中英双语简介、分类与权限筛选及高清预览。",
   metricPlugins: "收录插件",
   metricReleases: "历史版本",
   metricSize: "压缩体积",
   metricSynced: "上次同步",
   installTitle: "添加到 Orca 插件市场",
   copyUrl: "复制地址",
   copied: "已复制",
   installHint:
    '在 Orca 中打开 <strong>Settings → Plugins → Add marketplace</strong>，粘贴上方地址并将 Ref 设为 <code>main</code>。',
   viewLiteRepo: "轻量镜像仓库 ↗",
   viewUpstreamRepo: "上游官方目录 ↗",
   searchPlaceholder: "搜索插件名称、中英文简介、ID、作者或分类...",
   sortLabel: "排序方式",
   sortNewest: "最新加入",
   sortOldest: "最早加入",
   sortUpdated: "最近更新",
   sortStars: "最多 Stars",
   sortReleases: "版本最活跃",
   sortName: "名称 A → Z",
   allCategories: "全部分类",
   allExec: "全部权限",
   previewOnly: "仅看有预览图",
   resetFilters: "重置筛选",
   resultCount: (shown, total) => `共找到 ${total} 个插件` + (shown < total ? `（已显示 ${shown}）` : ""),
   loadMore: (remaining) => `加载更多（剩余 ${remaining} 个）`,
   loadErrorTitle: "加载插件数据失败",
   emptyTitle: "没有找到匹配的插件",
   emptyDesc: "试试调整关键词、切换分类或重置当前筛选条件。",
   footerNote:
    "数据同步自 <strong>stablyai/orca-community-plugins</strong>，经 WebP 轻量优化并自动发布至 GitHub Pages。",
   footerMeta: (meta) =>
    `上游提交 ${meta.upstreamCommit ? meta.upstreamCommit.slice(0, 10) : "—"} · 中文翻译 ${meta.translatedCount}/${meta.pluginCount}`,
   dateJoined: "加入",
   dateUpdated: "更新",
   releasesCount: (n) => `${n} 个版本`,
   shotsCount: (n) => `${n} 张截图`,
   clickToZoom: "点击查看大图",
   sectionDesc: "插件简介",
   showOriginal: "查看英文原文",
   hideOriginal: "收起英文原文",
   showChinese: "查看中文译文",
   hideChinese: "收起中文译文",
   sectionMeta: "详细信息",
   metaId: "插件 ID",
   metaRepo: "GitHub 仓库",
   metaStars: "GitHub Stars",
   metaFirstSeen: "首次收录",
   metaUpdatedAt: "最近更新",
   metaMinOrca: "最低 Orca 版本",
   metaLicense: "开源协议",
   metaExecution: "执行权限级别",
   sectionContributes: "功能贡献点 (Contributes)",
   sectionReleases: "版本历史",
   copyPluginId: "复制插件 ID",
   openGithub: "访问 GitHub ↗",
   copyRepoUrl: "复制仓库链接",
   copyMirrorUrl: "复制轻量镜像地址",
   copyShareLink: "复制插件分享链接",
   toastCopied: (label) => `已复制：${label}`,
   showAllContribs: (n) => `展开其余 ${n} 项`,
   categories: {
    commands: "命令工具",
    games: "趣味游戏",
    icons: "图标主题",
    integrations: "生态集成",
    keybindings: "快捷键",
    "language-packs": "界面语言包",
    languages: "编程语言",
    panels: "侧栏与面板",
    "terminal-themes": "终端配色",
    themes: "界面主题",
    "vm-recipes": "虚拟机配方",
   },
   executions: {
    data: {
     label: "data · 纯静态数据",
     short: "data",
     desc: "仅包含静态资源（如配色主题、图标、语法高亮、语言包），不执行任何脚本代码，安全级别最高。",
    },
    declarative: {
     label: "declarative · 声明式规则",
     short: "declarative",
     desc: "仅通过声明式配置扩展快捷键、模板或规则，不运行自定义后台进程。",
    },
    "sandboxed-ui": {
     label: "sandboxed-ui · 沙箱界面",
     short: "sandboxed-ui",
     desc: "在隔离沙箱中渲染自定义面板或编辑器，无法直接访问本地文件系统或执行任意系统命令。",
    },
    "trusted-worker": {
     label: "trusted-worker · 受信任后台",
     short: "trusted-worker",
     desc: "运行受信任的后台 Worker 进程以执行本地命令、状态栏监控或外部工具集成，安装前建议确认来源仓库。",
    },
   },
  },
  en: {
   pageTitle: "Orca Community Plugins Lite — Directory",
   brandTitle: "Orca Community Plugins",
   langSwitch: "中文",
   heroEyebrow: "Auto-synced every 6 hours with upstream Orca Community Plugins",
   heroHeading: "Explore Orca Community Plugins",
   heroSubtitle:
    "100% Orca Catalog v2–compatible lightweight mirror: 87%+ smaller via static WebP optimization, with bilingual descriptions, instant filtering, and full-size previews.",
   metricPlugins: "Plugins",
   metricReleases: "Releases",
   metricSize: "Assets Size",
   metricSynced: "Last Synced",
   installTitle: "Add to Orca Marketplace",
   copyUrl: "Copy URL",
   copied: "Copied",
   installHint:
    'Open <strong>Settings → Plugins → Add marketplace</strong> in Orca, paste the URL above, and set Ref to <code>main</code>.',
   viewLiteRepo: "Lite Mirror Repo ↗",
   viewUpstreamRepo: "Upstream Catalog ↗",
   searchPlaceholder: "Search plugins by name, Chinese/English description, ID, author, or category...",
   sortLabel: "Sort by",
   sortNewest: "Newest Added",
   sortOldest: "Oldest Added",
   sortUpdated: "Recently Updated",
   sortStars: "Most Stars",
   sortReleases: "Most Releases",
   sortName: "Name A → Z",
   allCategories: "All Categories",
   allExec: "All Tiers",
   previewOnly: "With Preview Only",
   resetFilters: "Reset Filters",
   resultCount: (shown, total) =>
    `${total} plugin${total === 1 ? "" : "s"} found` + (shown < total ? ` (showing ${shown})` : ""),
   loadMore: (remaining) => `Load more (${remaining} remaining)`,
   loadErrorTitle: "Failed to load catalog data",
   emptyTitle: "No matching plugins",
   emptyDesc: "Try adjusting your search keywords, category, or active filters.",
   footerNote:
    "Mirrored from <strong>stablyai/orca-community-plugins</strong>, WebP-optimized and automatically published via GitHub Pages.",
   footerMeta: (meta) =>
    `Upstream ${meta.upstreamCommit ? meta.upstreamCommit.slice(0, 10) : "—"} · ZH translations ${meta.translatedCount}/${meta.pluginCount}`,
   dateJoined: "Added",
   dateUpdated: "Updated",
   releasesCount: (n) => `${n} releases`,
   shotsCount: (n) => `${n} screenshot${n === 1 ? "" : "s"}`,
   clickToZoom: "Click to enlarge",
   sectionDesc: "Description",
   showOriginal: "Show Original",
   hideOriginal: "Hide Original",
   showChinese: "Show Chinese Translation",
   hideChinese: "Hide Chinese Translation",
   sectionMeta: "Metadata",
   metaId: "Plugin ID",
   metaRepo: "GitHub Repository",
   metaStars: "GitHub Stars",
   metaFirstSeen: "First Seen",
   metaUpdatedAt: "Last Updated",
   metaMinOrca: "Minimum Orca",
   metaLicense: "License",
   metaExecution: "Execution Tier",
   sectionContributes: "Contributes",
   sectionReleases: "Release History",
   copyPluginId: "Copy Plugin ID",
   openGithub: "Open GitHub ↗",
   copyRepoUrl: "Copy Repo URL",
   copyMirrorUrl: "Copy Lite Mirror URL",
   copyShareLink: "Copy Share Link",
   toastCopied: (label) => `Copied: ${label}`,
   showAllContribs: (n) => `Show ${n} more`,
   categories: {
    commands: "Commands",
    games: "Games",
    icons: "Icons",
    integrations: "Integrations",
    keybindings: "Keybindings",
    "language-packs": "Language Packs",
    languages: "Languages",
    panels: "Panels",
    "terminal-themes": "Terminal Themes",
    themes: "Themes",
    "vm-recipes": "VM Recipes",
   },
   executions: {
    data: {
     label: "data · Static Data",
     short: "data",
     desc: "Static assets only (themes, icons, grammars, language packs). Executes no plugin code.",
    },
    declarative: {
     label: "declarative · Declarative",
     short: "declarative",
     desc: "Declarative configuration such as keybindings or templates without running a worker process.",
    },
    "sandboxed-ui": {
     label: "sandboxed-ui · Sandboxed UI",
     short: "sandboxed-ui",
     desc: "Renders custom panels or editors inside an isolated sandbox without direct host system access.",
    },
    "trusted-worker": {
     label: "trusted-worker · Trusted Worker",
     short: "trusted-worker",
     desc: "Runs a trusted background worker process for local commands and tool integrations. Review source repo before installing.",
    },
   },
  },
 };
 const state = {
  lang: "zh",
  theme: "dark",
  query: "",
  sort: "newest",
  category: "all",
  execution: "all",
  previewOnly: false,
  activePluginId: null,
  meta: null,
  plugins: [],
  filtered: [],
  renderedCount: 0,
  lightboxImages: [],
  lightboxIndex: 0,
 };
 const dom = {};
 let observer = null;
 let toastTimer = null;
 let searchDebounce = null;
 function $(id) {
  return document.getElementById(id);
 }
 function escHtml(str) {
  return String(str ?? "")
   .replace(/&/g, "&amp;")
   .replace(/</g, "&lt;")
   .replace(/>/g, "&gt;")
   .replace(/"/g, "&quot;")
   .replace(/'/g, "&#39;");
 }
 function t() {
  return I18N[state.lang] || I18N.zh;
 }
 function formatBytesMiB(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return "—";
  return (bytes / (1024 * 1024)).toFixed(2) + " MiB";
 }
 function formatShortDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso.slice(0, 10);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
 }
 function formatDateTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  return `${y}-${m}-${day} ${hh}:${mm}`;
 }
 function parseTs(iso) {
  if (!iso) return 0;
  const ms = Date.parse(iso);
  return Number.isNaN(ms) ? 0 : ms;
 }
 function hasPreview(plugin) {
  const imgs = plugin.images || {};
  return Boolean(imgs.cover || (imgs.screenshots && imgs.screenshots.length > 0));
 }
 function getMonogram(name) {
  const clean = (name || "?").trim();
  const words = clean.split(/[\s\-_./]+/).filter(Boolean);
  if (words.length >= 2 && /^[A-Za-z0-9]/.test(words[0]) && /^[A-Za-z0-9]/.test(words[1])) {
   return (words[0][0] + words[1][0]).toUpperCase();
  }
  return clean.slice(0, 2).toUpperCase();
 }
 function getPluginGradient(plugin) {
  const firstCat = (plugin.categories && plugin.categories[0]) || "default";
  return CATEGORY_GRADIENTS[firstCat] || CATEGORY_GRADIENTS.default;
 }
 function getCategoryLabel(cat) {
  return t().categories[cat] || cat;
 }
 function getPrimaryDesc(plugin) {
  if (state.lang === "zh") {
   return plugin.descZh || plugin.description || "";
  }
  return plugin.description || plugin.descZh || "";
 }
 function showToast(msg) {
  dom.toast.textContent = msg;
  dom.toast.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
   dom.toast.classList.add("hidden");
  }, 2200);
 }
 async function copyText(text, label) {
  try {
   if (navigator.clipboard && navigator.clipboard.writeText) {
    await navigator.clipboard.writeText(text);
   } else {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
   }
   showToast(t().toastCopied(label || text));
   return true;
  } catch (_e) {
   showToast(text);
   return false;
  }
 }
 function initStateFromUrlAndStorage() {
  const params = new URLSearchParams(window.location.search);
  let savedLang = null;
  try {
   savedLang = localStorage.getItem("orca_lite_lang");
  } catch (_e) {}
  const urlLang = params.get("lang");
  if (urlLang === "en" || urlLang === "zh") {
   state.lang = urlLang;
  } else if (savedLang === "en" || savedLang === "zh") {
   state.lang = savedLang;
  } else {
   state.lang = "zh";
  }
  try {
   state.theme = localStorage.getItem("orca_lite_theme") || document.documentElement.getAttribute("data-theme") || "dark";
  } catch (_e) {
   state.theme = "dark";
  }
  document.documentElement.setAttribute("data-theme", state.theme);
  state.query = params.get("q") || "";
  const sortParam = params.get("sort");
  if (["newest", "oldest", "updated", "stars", "releases", "name"].includes(sortParam)) {
   state.sort = sortParam;
  }
  const catParam = params.get("cat");
  if (catParam && (catParam === "all" || CATEGORY_ORDER.includes(catParam))) {
   state.category = catParam;
  }
  const execParam = params.get("exec");
  if (execParam && (execParam === "all" || EXECUTION_ORDER.includes(execParam))) {
   state.execution = execParam;
  }
  state.previewOnly = params.get("preview") === "1";
  state.activePluginId = params.get("plugin") || null;
 }
 function syncUrlParams() {
  const params = new URLSearchParams();
  if (state.query.trim()) params.set("q", state.query.trim());
  if (state.sort !== "newest") params.set("sort", state.sort);
  if (state.category !== "all") params.set("cat", state.category);
  if (state.execution !== "all") params.set("exec", state.execution);
  if (state.previewOnly) params.set("preview", "1");
  if (state.lang !== "zh") params.set("lang", state.lang);
  if (state.activePluginId) params.set("plugin", state.activePluginId);
  const qs = params.toString();
  const nextUrl = window.location.pathname + (qs ? "?" + qs : "") + window.location.hash;
  try {
   window.history.replaceState(null, "", nextUrl);
  } catch (_e) {}
 }
 function applyStaticI18n() {
  const dict = t();
  document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
  document.title = dict.pageTitle;
  dom.langToggleLabel.textContent = dict.langSwitch;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
   const key = el.getAttribute("data-i18n");
   const val = dict[key];
   if (typeof val === "string") {
    if (key === "installHint" || key === "footerNote") {
     el.innerHTML = val;
    } else {
     el.textContent = val;
    }
   }
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
   const key = el.getAttribute("data-i18n-placeholder");
   if (typeof dict[key] === "string") {
    el.setAttribute("placeholder", dict[key]);
   }
  });
  if (state.meta) {
   renderMeta(state.meta);
  }
 }
 function renderMeta(meta) {
  dom.metricPlugins.textContent = meta.pluginCount.toLocaleString();
  dom.metricReleases.textContent = meta.releaseCount.toLocaleString();
  const sizeText = formatBytesMiB(meta.assetsBytes);
  dom.metricSize.textContent =
   meta.savingsPct != null ? `${sizeText} (-${meta.savingsPct}%)` : sizeText;
  dom.metricSynced.textContent = formatShortDate(meta.syncedAt);
  dom.metricSynced.title = formatDateTime(meta.syncedAt);
  if (meta.mirrorGitUrl) dom.mirrorGitUrl.textContent = meta.mirrorGitUrl;
  if (meta.mirrorRepoUrl) {
   dom.mirrorRepoLink.href = meta.mirrorRepoUrl;
   dom.repoHeaderLink.href = meta.mirrorRepoUrl;
  }
  if (meta.upstreamRepoUrl) {
   dom.upstreamRepoLink.href = meta.upstreamRepoUrl;
  }
  dom.footerMeta.textContent = t().footerMeta(meta);
 }
 function buildSearchIndex(plugins) {
  for (const p of plugins) {
   p._firstSeenTs = parseTs(p.firstSeen);
   p._updatedTs = parseTs(p.updatedAt);
   p._hasPreview = hasPreview(p);
   const contribText = (p.contributes || [])
    .map((c) => `${c.kind || ""} ${c.name || ""}`)
    .join(" ");
   const catZh = (p.categories || []).map((c) => I18N.zh.categories[c] || "").join(" ");
   const catEn = (p.categories || []).map((c) => I18N.en.categories[c] || "").join(" ");
   p._search = [
    p.name,
    p.id,
    p.author,
    p.repoSlug,
    p.description,
    p.descZh,
    (p.categories || []).join(" "),
    catZh,
    catEn,
    p.execution,
    p.license,
    contribText,
   ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
  }
 }
 function matchesBaseFilters(p, tokens) {
  if (state.execution !== "all" && p.execution !== state.execution) return false;
  if (state.previewOnly && !p._hasPreview) return false;
  for (let i = 0; i < tokens.length; i++) {
   if (!p._search.includes(tokens[i])) return false;
  }
  return true;
 }
 function computeAndRender() {
  const tokens = state.query
   .trim()
   .toLowerCase()
   .split(/\s+/)
   .filter(Boolean);
  // First pass: base filters (everything except category) so category pills show live counts
  const baseMatched = [];
  const catCounts = Object.create(null);
  for (const c of CATEGORY_ORDER) catCounts[c] = 0;
  for (let i = 0; i < state.plugins.length; i++) {
   const p = state.plugins[i];
   if (!matchesBaseFilters(p, tokens)) continue;
   baseMatched.push(p);
   const cats = p.categories || [];
   for (let j = 0; j < cats.length; j++) {
    const c = cats[j];
    catCounts[c] = (catCounts[c] || 0) + 1;
   }
  }
  const filtered =
   state.category === "all"
    ? baseMatched
    : baseMatched.filter((p) => (p.categories || []).includes(state.category));
  // Sort
  filtered.sort((a, b) => {
   switch (state.sort) {
    case "oldest":
     return a._firstSeenTs - b._firstSeenTs || a.name.localeCompare(b.name);
    case "updated":
     return b._updatedTs - a._updatedTs || b._firstSeenTs - a._firstSeenTs;
    case "stars":
     return b.stars - a.stars || b._firstSeenTs - a._firstSeenTs;
    case "releases":
     return b.releaseCount - a.releaseCount || b._updatedTs - a._updatedTs;
    case "name":
     return a.name.localeCompare(b.name, undefined, { sensitivity: "base" });
    case "newest":
    default:
     return b._firstSeenTs - a._firstSeenTs || b._updatedTs - a._updatedTs;
   }
  });
  state.filtered = filtered;
  state.renderedCount = 0;
  renderCategoryBar(baseMatched.length, catCounts);
  renderExecBar();
  updateControlStates();
  dom.pluginGrid.innerHTML = "";
  if (filtered.length === 0) {
   dom.emptyState.classList.remove("hidden");
   dom.loadMoreWrap.classList.add("hidden");
   dom.resultCount.textContent = t().resultCount(0, 0);
  } else {
   dom.emptyState.classList.add("hidden");
   appendNextBatch();
  }
  syncUrlParams();
 }
 function renderCategoryBar(allCount, catCounts) {
  const frag = document.createDocumentFragment();
  const allBtn = document.createElement("button");
  allBtn.type = "button";
  allBtn.className = "cat-pill" + (state.category === "all" ? " active" : "");
  allBtn.setAttribute("role", "tab");
  allBtn.setAttribute("aria-selected", String(state.category === "all"));
  allBtn.dataset.cat = "all";
  allBtn.innerHTML = `<span>${escHtml(t().allCategories)}</span><span class="cat-count">${allCount}</span>`;
  frag.appendChild(allBtn);
  for (const cat of CATEGORY_ORDER) {
   const count = catCounts[cat] || 0;
   const btn = document.createElement("button");
   btn.type = "button";
   btn.className = "cat-pill" + (state.category === cat ? " active" : "");
   btn.setAttribute("role", "tab");
   btn.setAttribute("aria-selected", String(state.category === cat));
   btn.dataset.cat = cat;
   btn.innerHTML = `<span>${escHtml(getCategoryLabel(cat))}</span><span class="cat-count">${count}</span>`;
   frag.appendChild(btn);
  }
  dom.categoryBar.innerHTML = "";
  dom.categoryBar.appendChild(frag);
 }
 function renderExecBar() {
  const dict = t();
  const frag = document.createDocumentFragment();
  const allBtn = document.createElement("button");
  allBtn.type = "button";
  allBtn.className = "exec-pill" + (state.execution === "all" ? " active" : "");
  allBtn.dataset.exec = "all";
  allBtn.textContent = dict.allExec;
  frag.appendChild(allBtn);
  for (const tier of EXECUTION_ORDER) {
   const info = dict.executions[tier];
   const btn = document.createElement("button");
   btn.type = "button";
   btn.className = "exec-pill" + (state.execution === tier ? " active" : "");
   btn.dataset.exec = tier;
   btn.title = info.desc;
   btn.innerHTML = `<span class="tier-dot ${escHtml(tier)}" aria-hidden="true"></span><span>${escHtml(info.short)}</span>`;
   frag.appendChild(btn);
  }
  dom.execFilterGroup.innerHTML = "";
  dom.execFilterGroup.appendChild(frag);
  if (state.execution !== "all" && dict.executions[state.execution]) {
   const info = dict.executions[state.execution];
   dom.execInfoBanner.innerHTML = `<span class="tier-badge ${escHtml(state.execution)}"><span class="tier-dot ${escHtml(state.execution)}"></span>${escHtml(info.label)}</span><span>${escHtml(info.desc)}</span>`;
   dom.execInfoBanner.classList.remove("hidden");
  } else {
   dom.execInfoBanner.classList.add("hidden");
  }
 }
 function updateControlStates() {
  const hasQuery = state.query.trim().length > 0;
  dom.searchClear.classList.toggle("hidden", !hasQuery);
  dom.searchKbd.classList.toggle("hidden", hasQuery);
  const hasActiveFilter =
   hasQuery ||
   state.category !== "all" ||
   state.execution !== "all" ||
   state.previewOnly ||
   state.sort !== "newest";
  dom.resetFiltersBtn.classList.toggle("hidden", !hasActiveFilter);
 }
 function createCardElement(p) {
  const dict = t();
  const imgs = p.images || {};
  const coverImg = imgs.cover || (imgs.screenshots && imgs.screenshots[0]) || null;
  const shotCount = imgs.screenshots ? imgs.screenshots.length : 0;
  const gradient = getPluginGradient(p);
  const monogram = getMonogram(p.name);
  const tierInfo = dict.executions[p.execution] || { short: p.execution };
  const card = document.createElement("article");
  card.className = "plugin-card";
  card.tabIndex = 0;
  card.setAttribute("role", "button");
  card.dataset.pluginId = p.id;
  let coverHtml;
  if (coverImg) {
   coverHtml = `<img class="cover-img" src="${escHtml(coverImg.path)}" alt="${escHtml(coverImg.alt || p.name)}" loading="lazy" decoding="async" />`;
  } else if (imgs.icon) {
   coverHtml = `<div class="card-placeholder" style="background:${gradient}">
<img class="placeholder-icon" src="${escHtml(imgs.icon.path)}" alt="${escHtml(p.name)}" loading="lazy" decoding="async" />
<span class="placeholder-sub">${escHtml(getCategoryLabel((p.categories && p.categories[0]) || ""))}</span>
</div>`;
  } else {
   coverHtml = `<div class="card-placeholder" style="background:${gradient}">
<div class="placeholder-monogram" aria-hidden="true">${escHtml(monogram)}</div>
<span class="placeholder-sub">${escHtml(getCategoryLabel((p.categories && p.categories[0]) || ""))}</span>
</div>`;
  }
  const shotsBadgeHtml =
   shotCount > 0
    ? `<span class="cover-shots-pill">🖼 ${escHtml(dict.shotsCount(shotCount))}</span>`
    : "";
  const iconHtml = imgs.icon
   ? `<img class="card-icon" src="${escHtml(imgs.icon.path)}" alt="" loading="lazy" decoding="async" />`
   : `<div class="card-icon-fallback" style="background:${gradient}" aria-hidden="true">${escHtml(monogram)}</div>`;
  const cats = p.categories || [];
  const visibleCats = cats.slice(0, 2);
  const extraCats = cats.length - visibleCats.length;
  const catChipsHtml =
   visibleCats
    .map(
     (c) =>
      `<span class="tag-chip clickable" data-filter-cat="${escHtml(c)}">${escHtml(getCategoryLabel(c))}</span>`
    )
    .join("") +
   (extraCats > 0 ? `<span class="tag-chip">+${extraCats}</span>` : "");
  const showUpdated = state.sort === "updated";
  const dateLabel = showUpdated ? dict.dateUpdated : dict.dateJoined;
  const dateVal = formatShortDate(showUpdated ? p.updatedAt : p.firstSeen);
  const starsHtml = `<span class="meta-stars" title="GitHub Stars">★ ${p.stars.toLocaleString()}</span>`;
  const relsHtml =
   p.releaseCount > 1
    ? `<span>${escHtml(dict.releasesCount(p.releaseCount))}</span>`
    : "";
  card.innerHTML = `
<div class="card-cover">
${coverHtml}
<span class="tier-badge ${escHtml(p.execution)} cover-badge-tr" title="${escHtml(tierInfo.desc || p.execution)}">
<span class="tier-dot ${escHtml(p.execution)}" aria-hidden="true"></span>
${escHtml(tierInfo.short)}
</span>
${shotsBadgeHtml}
</div>
<div class="card-body">
<div class="card-header-row">
${iconHtml}
<div class="card-title-block">
<div class="card-title-line">
<h3 class="card-title" title="${escHtml(p.name)}">${escHtml(p.name)}</h3>
${p.version ? `<span class="version-pill">v${escHtml(p.version)}</span>` : ""}
</div>
<div class="card-meta-line">
<span class="meta-author" title="${escHtml(p.repoSlug || p.author)}">@${escHtml(p.author)}</span>
${starsHtml}
${relsHtml}
</div>
</div>
</div>
<p class="card-desc">${escHtml(getPrimaryDesc(p))}</p>
<div class="card-footer">
<div class="card-tags">${catChipsHtml}</div>
<span class="card-date">${escHtml(dateLabel)} ${escHtml(dateVal)}</span>
</div>
</div>
  `;
  return card;
 }
 function appendNextBatch() {
  const total = state.filtered.length;
  if (state.renderedCount >= total) {
   dom.loadMoreWrap.classList.add("hidden");
   return;
  }
  const end = Math.min(state.renderedCount + PAGE_SIZE, total);
  const frag = document.createDocumentFragment();
  for (let i = state.renderedCount; i < end; i++) {
   frag.appendChild(createCardElement(state.filtered[i]));
  }
  dom.pluginGrid.appendChild(frag);
  state.renderedCount = end;
  const remaining = total - state.renderedCount;
  dom.resultCount.textContent = t().resultCount(state.renderedCount, total);
  if (remaining > 0) {
   dom.loadMoreWrap.classList.remove("hidden");
   dom.loadMoreBtn.textContent = t().loadMore(remaining);
  } else {
   dom.loadMoreWrap.classList.add("hidden");
  }
 }
 function collectGalleryImages(p) {
  const imgs = p.images || {};
  const list = [];
  const seen = new Set();
  if (imgs.cover && imgs.cover.path) {
   seen.add(imgs.cover.path);
   list.push(imgs.cover);
  }
  if (Array.isArray(imgs.screenshots)) {
   for (const s of imgs.screenshots) {
    if (s && s.path && !seen.has(s.path)) {
     seen.add(s.path);
     list.push(s);
    }
   }
  }
  return list;
 }
 function openModal(pluginId) {
  const p = state.plugins.find((item) => item.id === pluginId);
  if (!p) return;
  state.activePluginId = p.id;
  syncUrlParams();
  const dict = t();
  const imgs = p.images || {};
  const gallery = collectGalleryImages(p);
  const gradient = getPluginGradient(p);
  const monogram = getMonogram(p.name);
  const tierInfo = dict.executions[p.execution] || { label: p.execution, desc: "" };
  const iconHtml = imgs.icon
   ? `<img class="modal-icon" src="${escHtml(imgs.icon.path)}" alt="${escHtml(p.name)}" />`
   : `<div class="modal-icon-fallback" style="background:${gradient}" aria-hidden="true">${escHtml(monogram)}</div>`;
  const hasDiffTranslation =
   Boolean(p.descZh) && Boolean(p.description) && p.descZh.trim() !== p.description.trim();
  const primaryDesc = getPrimaryDesc(p);
  const secondaryDesc = state.lang === "zh" ? p.description : p.descZh;
  const toggleLabelShow = state.lang === "zh" ? dict.showOriginal : dict.showChinese;
  const toggleLabelHide = state.lang === "zh" ? dict.hideOriginal : dict.hideChinese;
  let galleryHtml = "";
  if (gallery.length > 0) {
   const thumbsHtml =
    gallery.length > 1
     ? `<div class="modal-thumbs">${gallery
       .map(
        (img, idx) =>
         `<button type="button" class="modal-thumb${idx === 0 ? " active" : ""}" data-thumb-idx="${idx}" aria-label="Image ${idx + 1}">
<img src="${escHtml(img.path)}" alt="${escHtml(img.alt || p.name)}" loading="lazy" />
</button>`
       )
       .join("")}</div>`
     : "";
   galleryHtml = `
<div class="modal-gallery">
<div class="modal-stage" id="modalStage" data-img-idx="0" role="button" tabindex="0">
<img id="modalStageImg" src="${escHtml(gallery[0].path)}" alt="${escHtml(gallery[0].alt || p.name)}" />
<span class="stage-zoom-hint">🔍 ${escHtml(dict.clickToZoom)} (${gallery.length})</span>
</div>
${thumbsHtml}
</div>
   `;
  }
  const categoriesHtml = (p.categories || [])
   .map((c) => `<span class="tag-chip">${escHtml(getCategoryLabel(c))}</span>`)
   .join("");
  const contribs = p.contributes || [];
  const INITIAL_CONTRIBS = 24;
  let contribsHtml = "";
  if (contribs.length > 0) {
   const renderChip = (c) =>
    `<span class="contrib-chip"><span class="contrib-kind">${escHtml(c.kind)}</span>${c.name ? `<span>${escHtml(c.name)}</span>` : ""}</span>`;
   const headChips = contribs.slice(0, INITIAL_CONTRIBS).map(renderChip).join("");
   const restChips =
    contribs.length > INITIAL_CONTRIBS
     ? `<div id="extraContribs" class="contrib-list hidden" style="margin-top:7px">${contribs.slice(INITIAL_CONTRIBS).map(renderChip).join("")}</div>
<button type="button" id="expandContribsBtn" class="btn-ghost btn-sm" style="margin-top:8px">${escHtml(dict.showAllContribs(contribs.length - INITIAL_CONTRIBS))}</button>`
     : "";
   contribsHtml = `
<div class="modal-section">
<div class="modal-section-head">
<h3 class="modal-section-title">${escHtml(dict.sectionContributes)} (${contribs.length})</h3>
</div>
<div class="contrib-list">${headChips}</div>
${restChips}
</div>
   `;
  }
  const releasesHtml = (p.releases || [])
   .map(
    (r) => `
<div class="release-row">
<div class="release-row-left">
<span class="version-pill">v${escHtml(r.version)}</span>
${r.execution ? `<span class="tier-badge ${escHtml(r.execution)}"><span class="tier-dot ${escHtml(r.execution)}"></span>${escHtml(r.execution)}</span>` : ""}
</div>
<div class="release-row-right">
${r.minimumOrca ? `<span>Orca ≥ ${escHtml(r.minimumOrca)}</span>` : ""}
<span>${escHtml(formatDateTime(r.updatedAt))}</span>
</div>
</div>`
   )
   .join("");
  dom.modalContent.innerHTML = `
<div class="modal-header">
${iconHtml}
<div class="modal-title-wrap">
<div class="modal-title-row">
<h2 id="modalTitle">${escHtml(p.name)}</h2>
${p.version ? `<span class="version-pill">v${escHtml(p.version)}</span>` : ""}
<span class="tier-badge ${escHtml(p.execution)}">
<span class="tier-dot ${escHtml(p.execution)}"></span>
${escHtml(tierInfo.short || p.execution)}
</span>
</div>
<div class="modal-sub">
<span>@${escHtml(p.author)}</span>
<span class="meta-stars">★ ${p.stars.toLocaleString()}</span>
${categoriesHtml}
</div>
</div>
</div>
<div class="modal-actions-row">
${p.repo ? `<a class="btn-primary btn-sm" href="${escHtml(p.repo)}" target="_blank" rel="noopener noreferrer">${escHtml(dict.openGithub)}</a>` : ""}
<button type="button" class="btn-secondary btn-sm" data-copy-val="${escHtml(p.id)}" data-copy-label="${escHtml(p.id)}">${escHtml(dict.copyPluginId)}</button>
${p.repo ? `<button type="button" class="btn-secondary btn-sm" data-copy-val="${escHtml(p.repo)}" data-copy-label="${escHtml(p.repoSlug || p.repo)}">${escHtml(dict.copyRepoUrl)}</button>` : ""}
<button type="button" class="btn-secondary btn-sm" data-copy-val="${escHtml((state.meta && state.meta.mirrorGitUrl) || "")}" data-copy-label="Lite Mirror URL">${escHtml(dict.copyMirrorUrl)}</button>
<button type="button" class="btn-ghost btn-sm" id="copyShareBtn">${escHtml(dict.copyShareLink)}</button>
</div>
${galleryHtml}
<div class="modal-section">
<div class="modal-section-head">
<h3 class="modal-section-title">${escHtml(dict.sectionDesc)}</h3>
${hasDiffTranslation ? `<button type="button" class="btn-ghost btn-sm" id="toggleOrigDescBtn" data-show-label="${escHtml(toggleLabelShow)}" data-hide-label="${escHtml(toggleLabelHide)}">${escHtml(toggleLabelShow)}</button>` : ""}
</div>
<div class="modal-desc-box">
<div>${escHtml(primaryDesc)}</div>
${hasDiffTranslation ? `<div id="secondaryDescBlock" class="modal-desc-secondary hidden">${escHtml(secondaryDesc)}</div>` : ""}
</div>
</div>
<div class="modal-section">
<div class="modal-section-head">
<h3 class="modal-section-title">${escHtml(dict.sectionMeta)}</h3>
</div>
<div class="meta-grid">
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaId)}</span>
<span class="meta-box-val"><code>${escHtml(p.id)}</code></span>
</div>
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaRepo)}</span>
<span class="meta-box-val">${p.repo ? `<a href="${escHtml(p.repo)}" target="_blank" rel="noopener noreferrer">${escHtml(p.repoSlug || p.repo)}</a>` : "—"}</span>
</div>
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaStars)}</span>
<span class="meta-box-val">★ ${p.stars.toLocaleString()}</span>
</div>
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaFirstSeen)}</span>
<span class="meta-box-val">${escHtml(formatDateTime(p.firstSeen))}</span>
</div>
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaUpdatedAt)}</span>
<span class="meta-box-val">${escHtml(formatDateTime(p.updatedAt))}</span>
</div>
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaMinOrca)}</span>
<span class="meta-box-val">${p.minimumOrca ? `v${escHtml(p.minimumOrca)}` : "—"}</span>
</div>
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaLicense)}</span>
<span class="meta-box-val">${escHtml(p.license || "—")}</span>
</div>
<div class="meta-box">
<span class="meta-box-label">${escHtml(dict.metaExecution)}</span>
<span class="meta-box-val">${escHtml(tierInfo.label || p.execution)}</span>
</div>
</div>
${tierInfo.desc ? `<div class="exec-explain-box"><span class="tier-dot ${escHtml(p.execution)}"></span><span>${escHtml(tierInfo.desc)}</span></div>` : ""}
</div>
${contribsHtml}
<div class="modal-section">
<div class="modal-section-head">
<h3 class="modal-section-title">${escHtml(dict.sectionReleases)} (${(p.releases || []).length})</h3>
</div>
<div class="release-list">${releasesHtml}</div>
</div>
  `;
  // Wire modal internal controls
  const toggleOrigBtn = $("toggleOrigDescBtn");
  if (toggleOrigBtn) {
   toggleOrigBtn.addEventListener("click", () => {
    const block = $("secondaryDescBlock");
    const hidden = block.classList.toggle("hidden");
    toggleOrigBtn.textContent = hidden
     ? toggleOrigBtn.dataset.showLabel
     : toggleOrigBtn.dataset.hideLabel;
   });
  }
  const expandContribsBtn = $("expandContribsBtn");
  if (expandContribsBtn) {
   expandContribsBtn.addEventListener("click", () => {
    $("extraContribs").classList.remove("hidden");
    expandContribsBtn.remove();
   });
  }
  const shareBtn = $("copyShareBtn");
  if (shareBtn) {
   shareBtn.addEventListener("click", () => {
    copyText(window.location.href, p.name);
   });
  }
  dom.modalContent.querySelectorAll("[data-copy-val]").forEach((btn) => {
   btn.addEventListener("click", () => {
    copyText(btn.dataset.copyVal, btn.dataset.copyLabel);
   });
  });
  if (gallery.length > 0) {
   const stage = $("modalStage");
   const stageImg = $("modalStageImg");
   const thumbs = dom.modalContent.querySelectorAll(".modal-thumb");
   const selectGalleryIndex = (idx) => {
    const item = gallery[idx];
    if (!item) return;
    stage.dataset.imgIdx = String(idx);
    stageImg.src = item.path;
    stageImg.alt = item.alt || p.name;
    thumbs.forEach((th, i) => th.classList.toggle("active", i === idx));
   };
   thumbs.forEach((th) => {
    th.addEventListener("click", () => {
     const idx = Number(th.dataset.thumbIdx);
     selectGalleryIndex(idx);
    });
   });
   stage.addEventListener("click", () => {
    openLightbox(gallery, Number(stage.dataset.imgIdx || 0));
   });
   stage.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
     e.preventDefault();
     openLightbox(gallery, Number(stage.dataset.imgIdx || 0));
    }
   });
  }
  dom.detailModal.classList.remove("hidden");
  document.body.classList.add("no-scroll");
  dom.detailModal.querySelector(".modal-dialog").scrollTop = 0;
 }
 function closeModal() {
  if (dom.detailModal.classList.contains("hidden")) return;
  dom.detailModal.classList.add("hidden");
  if (dom.lightbox.classList.contains("hidden")) {
   document.body.classList.remove("no-scroll");
  }
  state.activePluginId = null;
  syncUrlParams();
 }
 function openLightbox(images, startIndex) {
  if (!images || images.length === 0) return;
  state.lightboxImages = images;
  state.lightboxIndex = Math.max(0, Math.min(startIndex || 0, images.length - 1));
  renderLightboxFrame();
  dom.lightbox.classList.remove("hidden");
  document.body.classList.add("no-scroll");
 }
 function renderLightboxFrame() {
  const list = state.lightboxImages;
  const item = list[state.lightboxIndex];
  if (!item) return;
  dom.lightboxImg.src = item.path;
  dom.lightboxImg.alt = item.alt || "";
  dom.lightboxAlt.textContent = item.alt || "";
  dom.lightboxCounter.textContent = `${state.lightboxIndex + 1} / ${list.length}`;
  const multi = list.length > 1;
  dom.lightboxPrev.classList.toggle("hidden", !multi);
  dom.lightboxNext.classList.toggle("hidden", !multi);
 }
 function stepLightbox(delta) {
  const len = state.lightboxImages.length;
  if (len <= 1) return;
  state.lightboxIndex = (state.lightboxIndex + delta + len) % len;
  renderLightboxFrame();
 }
 function closeLightbox() {
  if (dom.lightbox.classList.contains("hidden")) return;
  dom.lightbox.classList.add("hidden");
  if (dom.detailModal.classList.contains("hidden")) {
   document.body.classList.remove("no-scroll");
  }
 }
 function resetFilters() {
  state.query = "";
  state.sort = "newest";
  state.category = "all";
  state.execution = "all";
  state.previewOnly = false;
  dom.searchInput.value = "";
  dom.sortSelect.value = "newest";
  dom.previewOnlyToggle.checked = false;
  computeAndRender();
 }
 function bindEvents() {
  dom.langToggle.addEventListener("click", () => {
   state.lang = state.lang === "zh" ? "en" : "zh";
   try {
    localStorage.setItem("orca_lite_lang", state.lang);
   } catch (_e) {}
   applyStaticI18n();
   computeAndRender();
   if (state.activePluginId) {
    openModal(state.activePluginId);
   }
  });
  dom.themeToggle.addEventListener("click", () => {
   state.theme = state.theme === "dark" ? "light" : "dark";
   document.documentElement.setAttribute("data-theme", state.theme);
   try {
    localStorage.setItem("orca_lite_theme", state.theme);
   } catch (_e) {}
  });
  dom.copyMirrorBtn.addEventListener("click", async () => {
   const url = dom.mirrorGitUrl.textContent.trim();
   const ok = await copyText(url, url);
   if (ok) {
    const orig = t().copyUrl;
    dom.copyMirrorBtn.textContent = t().copied;
    setTimeout(() => {
     dom.copyMirrorBtn.textContent = orig;
    }, 1600);
   }
  });
  dom.searchInput.addEventListener("input", () => {
   clearTimeout(searchDebounce);
   searchDebounce = setTimeout(() => {
    state.query = dom.searchInput.value;
    computeAndRender();
   }, 90);
  });
  dom.searchClear.addEventListener("click", () => {
   state.query = "";
   dom.searchInput.value = "";
   dom.searchInput.focus();
   computeAndRender();
  });
  dom.sortSelect.addEventListener("change", () => {
   state.sort = dom.sortSelect.value;
   computeAndRender();
  });
  dom.categoryBar.addEventListener("click", (e) => {
   const btn = e.target.closest("[data-cat]");
   if (!btn) return;
   state.category = btn.dataset.cat;
   computeAndRender();
  });
  dom.execFilterGroup.addEventListener("click", (e) => {
   const btn = e.target.closest("[data-exec]");
   if (!btn) return;
   state.execution = btn.dataset.exec;
   computeAndRender();
  });
  dom.previewOnlyToggle.addEventListener("change", () => {
   state.previewOnly = dom.previewOnlyToggle.checked;
   computeAndRender();
  });
  dom.resetFiltersBtn.addEventListener("click", resetFilters);
  dom.emptyResetBtn.addEventListener("click", resetFilters);
  dom.loadMoreBtn.addEventListener("click", appendNextBatch);
  dom.pluginGrid.addEventListener("click", (e) => {
   const catChip = e.target.closest("[data-filter-cat]");
   if (catChip) {
    e.stopPropagation();
    state.category = catChip.dataset.filterCat;
    computeAndRender();
    return;
   }
   const card = e.target.closest(".plugin-card");
   if (card && card.dataset.pluginId) {
    openModal(card.dataset.pluginId);
   }
  });
  dom.pluginGrid.addEventListener("keydown", (e) => {
   if (e.key === "Enter" || e.key === " ") {
    const card = e.target.closest(".plugin-card");
    if (card && card.dataset.pluginId) {
     e.preventDefault();
     openModal(card.dataset.pluginId);
    }
   }
  });
  dom.modalCloseBtn.addEventListener("click", closeModal);
  dom.detailModal.addEventListener("click", (e) => {
   if (e.target === dom.detailModal) closeModal();
  });
  dom.lightboxClose.addEventListener("click", closeLightbox);
  dom.lightboxPrev.addEventListener("click", () => stepLightbox(-1));
  dom.lightboxNext.addEventListener("click", () => stepLightbox(1));
  dom.lightbox.addEventListener("click", (e) => {
   if (e.target === dom.lightbox) closeLightbox();
  });
  document.addEventListener("keydown", (e) => {
   if (!dom.lightbox.classList.contains("hidden")) {
    if (e.key === "Escape") closeLightbox();
    else if (e.key === "ArrowLeft") stepLightbox(-1);
    else if (e.key === "ArrowRight") stepLightbox(1);
    return;
   }
   if (!dom.detailModal.classList.contains("hidden")) {
    if (e.key === "Escape") closeModal();
    return;
   }
   if (
    e.key === "/" &&
    document.activeElement !== dom.searchInput &&
    !/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || "")
   ) {
    e.preventDefault();
    dom.searchInput.focus();
   }
  });
  dom.backToTopBtn.addEventListener("click", () => {
   window.scrollTo({ top: 0, behavior: "smooth" });
  });
  window.addEventListener(
   "scroll",
   () => {
    dom.backToTopBtn.classList.toggle("hidden", window.scrollY < 500);
   },
   { passive: true }
  );
  if ("IntersectionObserver" in window) {
   observer = new IntersectionObserver(
    (entries) => {
     if (entries.some((entry) => entry.isIntersecting)) {
      appendNextBatch();
     }
    },
    { rootMargin: "320px 0px" }
   );
   observer.observe(dom.scrollSentinel);
  }
 }
 async function init() {
  [
   "repoHeaderLink",
   "langToggle",
   "langToggleLabel",
   "themeToggle",
   "metricPlugins",
   "metricReleases",
   "metricSize",
   "metricSynced",
   "mirrorGitUrl",
   "copyMirrorBtn",
   "mirrorRepoLink",
   "upstreamRepoLink",
   "searchInput",
   "searchKbd",
   "searchClear",
   "sortSelect",
   "categoryBar",
   "execFilterGroup",
   "execInfoBanner",
   "previewOnlyToggle",
   "resultCount",
   "resetFiltersBtn",
   "loadingState",
   "errorState",
   "errorStateMsg",
   "emptyState",
   "emptyResetBtn",
   "pluginGrid",
   "loadMoreWrap",
   "scrollSentinel",
   "loadMoreBtn",
   "footerMeta",
   "backToTopBtn",
   "detailModal",
   "modalCloseBtn",
   "modalContent",
   "lightbox",
   "lightboxClose",
   "lightboxPrev",
   "lightboxNext",
   "lightboxImg",
   "lightboxAlt",
   "lightboxCounter",
   "toast",
  ].forEach((id) => {
   dom[id] = $(id);
  });
  initStateFromUrlAndStorage();
  applyStaticI18n();
  dom.searchInput.value = state.query;
  dom.sortSelect.value = state.sort;
  dom.previewOnlyToggle.checked = state.previewOnly;
  bindEvents();
  try {
   const resp = await fetch("data/catalog.json", { cache: "no-cache" });
   if (!resp.ok) throw new Error(`HTTP ${resp.status} ${resp.statusText}`);
   const payload = await resp.json();
   state.meta = payload.meta || null;
   state.plugins = Array.isArray(payload.plugins) ? payload.plugins : [];
   buildSearchIndex(state.plugins);
   dom.loadingState.classList.add("hidden");
   if (state.meta) renderMeta(state.meta);
   computeAndRender();
   if (state.activePluginId) {
    openModal(state.activePluginId);
   }
  } catch (err) {
   dom.loadingState.classList.add("hidden");
   dom.errorState.classList.remove("hidden");
   dom.errorStateMsg.textContent = String(err && err.message ? err.message : err);
  }
 }
 if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
 } else {
  init();
 }
})();
