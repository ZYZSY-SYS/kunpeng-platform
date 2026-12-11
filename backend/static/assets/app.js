/* ============================================================
 * 鲲鹏创新人才培养平台 v3 · 学生端
 * 展示型首页 + 顶部导航 + 右上角登录；内容公开，个性化需登录
 * ============================================================ */
const API = "";
const S = {
  token: localStorage.getItem("kp_token") || "",
  user: null,
  filter: { domain: "", kind: "", q: "", level: "", discipline: "" },
  resFilter: { kind: "", provider: "" },
  pathTarget: null,
};

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const esc = (s) => String(s == null ? "" : s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

const linkify = (s) => esc(s).replace(/(https?:\/\/[^\s<]+)/g,
  (u) => `<a href="${u}" target="_blank" rel="noopener noreferrer" style="color:var(--red)">${u}</a>`);

function toast(msg, err = false) {
  const el = document.createElement("div");
  el.className = "toast" + (err ? " err" : "");
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 2600);
}

async function api(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (S.token) headers.Authorization = "Bearer " + S.token;
  let resp;
  try {
    resp = await fetch(API + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (e) {
    showOffline();
    const err = new Error("平台服务未连接，请先启动服务后点「重试」");
    err.offline = true;
    throw err;
  }
  const bar = document.getElementById("offline-bar");
  if (bar) bar.remove();
  let data = null;
  try { data = await resp.json(); } catch (e) { /* 非 JSON */ }
  if (!resp.ok) {
    if (resp.status === 401) { S.token = ""; localStorage.removeItem("kp_token"); S.user = null; }
    const d = data && (data.detail || data.message);
    const msg = typeof d === "string" ? d : "请求失败 " + resp.status;
    const err = new Error(msg); err.status = resp.status;
    throw err;
  }
  return data;
}

function showOffline() {
  if (document.getElementById("offline-bar")) return;
  const bar = document.createElement("div");
  bar.id = "offline-bar";
  bar.style.cssText = "position:sticky;top:0;z-index:200;background:#fff4f4;color:#a40000;border-bottom:1px solid #f3c9c9;padding:10px 16px;font-size:13px;display:flex;gap:12px;align-items:center;justify-content:center";
  bar.innerHTML = '⚠️ 平台服务未连接。请双击项目里的「启动项目.bat」，等提示启动成功后点重试。'
    + '<button class="btn sm solid" id="offline-retry" style="margin-left:8px">重试</button>';
  document.body.prepend(bar);
  document.getElementById("offline-retry").onclick = () => location.reload();
}

/* ---------------- Markdown ---------------- */
function md(src) {
  if (!src) return "";
  const lines = String(src).split("\n");
  const out = [];
  let list = null, table = [], inTable = false;
  const inline = (t) => esc(t)
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\u0060([^\u0060]+)\u0060/g, "<code>$1</code>");
  const closeList = () => { if (list) { out.push("</" + list + ">"); list = null; } };
  const flushTable = () => {
    if (!inTable) return;
    const head = table[0].map((c) => "<th>" + inline(c.trim()) + "</th>").join("");
    const body = table.slice(2).map((r) =>
      "<tr>" + r.map((c) => "<td>" + inline(c.trim()) + "</td>").join("") + "</tr>").join("");
    out.push("<table><thead><tr>" + head + "</tr></thead><tbody>" + body + "</tbody></table>");
    inTable = false; table = [];
  };
  for (const raw of lines) {
    const line = raw.trim();
    if (line.startsWith("|")) { inTable = true; table.push(line.replace(/^\||\|$/g, "").split("|")); continue; }
    flushTable();
    if (!line) { closeList(); continue; }
    let m;
    if ((m = line.match(/^(#{1,4})\s+(.*)$/))) {
      closeList();
      const lv = Math.min(m[1].length + 1, 5);
      out.push("<h" + lv + ">" + inline(m[2]) + "</h" + lv + ">");
    } else if ((m = line.match(/^[-*]\s+(.*)$/))) {
      if (list !== "ul") { closeList(); out.push("<ul>"); list = "ul"; }
      out.push("<li>" + inline(m[1]) + "</li>");
    } else if ((m = line.match(/^\d+[.)]\s+(.*)$/))) {
      if (list !== "ol") { closeList(); out.push("<ol>"); list = "ol"; }
      out.push("<li>" + inline(m[1]) + "</li>");
    } else if (line.startsWith(">")) {
      closeList(); out.push("<blockquote>" + inline(line.replace(/^>\s?/, "")) + "</blockquote>");
    } else {
      closeList(); out.push("<p>" + inline(line) + "</p>");
    }
  }
  flushTable(); closeList();
  return out.join("\n");
}

const levelCls = (s) => (s >= 90 ? "s90" : s >= 70 ? "s70" : s >= 40 ? "s40" : "s0");
const levelText = (s) => (s >= 90 ? "精通" : s >= 70 ? "熟练" : s >= 40 ? "入门" : "未具备");

/* ---------------- 登录 ---------------- */
function loginModal(onDone) {
  $$(".modal-mask").forEach((m) => m.remove());
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <div class="between" style="margin-bottom:16px">
        <div><b style="font-size:18px">登录</b>
          <div class="tiny muted">登录后查看能力档案与学习路径</div></div>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <div class="field" style="margin-bottom:10px"><label>账号</label>
        <input class="input" id="lg-u" placeholder="student01" autocomplete="username"></div>
      <div class="field" style="margin-bottom:8px"><label>密码</label>
        <input class="input" id="lg-p" type="password" placeholder="Student@2026" autocomplete="current-password"></div>
      <div id="lg-err" class="small" style="color:var(--red);min-height:18px;margin-bottom:8px"></div>
      <button class="btn solid" style="width:100%;height:40px" id="lg-go">登录</button>
      <button class="btn ghost sm" style="width:100%;margin-top:6px" id="lg-reg">没有账号？注册</button>
      <div class="between" style="margin-top:14px">
        <button class="btn sm ghost" id="lg-fill">填入演示账号 ▾</button>
        <span class="tiny muted">学生 / 教师 / 企业</span>
      </div>
      <div id="lg-demo" style="display:none;margin-top:8px;border:1px solid var(--line);border-radius:6px;padding:6px">
        ${[
          ["学生（学习视角）", "student01", "Student@2026"],
          ["教师（教学上传/审核）", "teacher01", "Teacher@2026"],
          ["企业（招聘/发证）", "hr01", "Hr@2026"],
          ["管理员", "admin", "Admin@2026"],
        ].map(([label, u, p]) => `
          <button class="btn ghost sm" data-demo="${u}" data-demo-p="${p}"
            style="width:100%;justify-content:space-between;display:flex;margin:2px 0">
            <span>${label}</span>
            <span class="tiny muted">${u} / ${p}</span>
          </button>`).join("")}
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $("[data-close]", mask).onclick = close;
  const showErr = (msg) => { const el = $("#lg-err", mask); if (el) el.textContent = msg || ""; };
  const go = async () => {
    const username = $("#lg-u", mask).value.trim();
    const password = $("#lg-p", mask).value;
    if (!username || !password) { showErr("请填写账号和密码"); return; }
    const btn = $("#lg-go", mask);
    btn.disabled = true; btn.textContent = "登录中…";
    try {
      const d = await api("/api/auth/login", { method: "POST", body: { username, password } });
      S.token = d.access_token; S.user = d.user;
      localStorage.setItem("kp_token", S.token);
      close(); toast("欢迎，" + d.user.name);
      if (!d.user.goal && !d.user.onboard_done && d.user.role === "student") setTimeout(goalOnboarding, 250);
      if (onDone) onDone(); else render();
    } catch (e) {
      showErr(e.status === 401 ? "账号或密码错误（密码区分大小写）" : (e.message || "登录失败"));
      btn.disabled = false; btn.textContent = "登录";
    }
  };
  $("#lg-go", mask).onclick = go;
  $("#lg-fill", mask).onclick = () => {
    const box = $("#lg-demo", mask);
    box.style.display = box.style.display === "none" ? "block" : "none";
  };
  $$("[data-demo]", mask).forEach((b) => b.onclick = () => {
    $("#lg-u", mask).value = b.dataset.demo;
    $("#lg-p", mask).value = b.dataset.demoP;
    showErr("");
    $("#lg-demo", mask).style.display = "none";
    toast("已填入：" + b.dataset.demo);
  });
  $("#lg-reg", mask).onclick = () => { close(); registerModal(onDone); };
  $("#lg-p", mask).addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
  setTimeout(() => $("#lg-u", mask).focus(), 30);
}

function registerModal(onDone) {
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <div class="between" style="margin-bottom:16px">
        <div><b style="font-size:18px">注册</b><div class="tiny muted">注册即创建能力档案</div></div>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <div class="field" style="margin-bottom:8px"><label>账号（字母/数字/下划线）</label>
        <input class="input" id="rg-u" placeholder="如 zhangsan"></div>
      <div class="field" style="margin-bottom:8px"><label>密码（至少 6 位）</label>
        <input class="input" id="rg-p" type="password"></div>
      <div class="field" style="margin-bottom:8px"><label>姓名</label>
        <input class="input" id="rg-n" placeholder="真实姓名"></div>
      <div class="field" style="margin-bottom:8px"><label>院校（可选）</label>
        <input class="input" id="rg-s" placeholder="如 深圳职业技术大学"></div>
      <div id="rg-err" class="small" style="color:var(--red);min-height:18px;margin-bottom:6px"></div>
      <button class="btn solid" style="width:100%;height:40px" id="rg-go">注册并登录</button>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $("[data-close]", mask).onclick = close;
  $("#rg-go", mask).onclick = async () => {
    try {
      const d = await api("/api/auth/register", { method: "POST", body: {
        username: $("#rg-u", mask).value.trim(), password: $("#rg-p", mask).value,
        real_name: $("#rg-n", mask).value.trim(), school: $("#rg-s", mask).value.trim() } });
      S.token = d.access_token; S.user = d.user;
      localStorage.setItem("kp_token", S.token);
      close(); toast("注册成功"); if (onDone) onDone(); else render();
    } catch (e) {
      const el = $("#rg-err", mask);
      if (el) el.textContent = e.message;
    }
  };
}

function logout() {
  S.token = ""; S.user = null; localStorage.removeItem("kp_token");
  toast("已退出登录"); render();
}

function needLogin(tip) {
  loginModal(() => render());
}

/* ---------------- 顶部导航 ---------------- */
const NAVS = [
  ["home", "首页", "#/home"],
  ["courses", "课程", "#/courses"],
  ["competencies", "能力成长", "#/competencies"],
  ["practice", "练习", "#/projects"],
  ["jobs", "求职", "#/jobs"],
  ["resources", "资源社区", "#/resources"],
];

function header(active) {
  const nav = NAVS.map(([k, label, href]) =>
    `<a href="${href}" class="${active === k ? "on" : ""}">${label}</a>`).join("");
  const right = S.user
    ? `<div class="user-wrap">
         <div class="user-chip" id="user-chip"><span class="avatar">${esc(S.user.name.slice(-1))}</span>
           <span>${esc(S.user.name)}</span><span class="tiny muted">▾</span></div>
         <div class="user-menu" id="user-menu">
           ${S.user.role === "student" ? `<a href="#/workbench">个人中心</a>
           <a href="#/interview">AI 面试</a>` : ""}
           ${S.user.role === "teacher" ? `<a href="#/workbench">个人中心</a>
           <a href="/admin">教学中心</a>` : ""}
           ${S.user.role === "admin" ? '<a href="/admin">管理后台</a>' : ""}
           ${S.user.role === "hr" ? `<a href="#/workbench">个人中心</a>
           <a href="/admin">招聘中心</a>` : ""}
           <button id="logout-btn">退出登录</button>
         </div>
       </div>`
    : `<button class="login-btn" id="login-btn">登录</button>`;
  return `
  <header class="site-head">
    <div class="inner">
      <a class="brand" href="#/home">
        <span class="mark">K</span>
        <span><b>鲲鹏创新人才培养</b><span>能力驱动 · 认证就业</span></span>
      </a>
      <nav class="site-nav">${nav}</nav>
      <div class="head-right">
        <div class="head-search"><input id="top-q" placeholder="搜索课程 / 能力 / 资源"></div>
        ${S.user ? '<button class="msg-btn" id="msg-btn" title="消息">💬<i class="msg-badge" id="msg-badge" hidden></i></button>' : ""}
        ${right}
      </div>
    </div>
  </header>`;
}

const footer = () => `
  <footer class="site-foot"><div class="inner">
    <span>© 2026 鲲鹏创新人才培养平台 · 教学演示用途</span>
    <span>课程与能力数据为演示内容 ｜ <a href="/admin" style="color:var(--red)">教学端</a> ｜ <a href="/admin#/talent" style="color:var(--red)">招聘端</a></span>
  </div></footer>`;

function centerTabs(active) {
  const items = [["workbench", "个人中心", "#/workbench"], ["goals", "学习目标", "#/goals"],
                 ["chain", "知识链", "#/chain"], ["path", "规划路径", "#/path"]];
  const ordered = [...items.filter((x) => x[0] === active), ...items.filter((x) => x[0] !== active)];
  return `<div class="practice-tabs">${ordered.map(([k, label, href]) =>
    `<a class="btn sm ${k === active ? "solid" : ""}" href="${href}">${label}</a>`).join("")}</div>`;
}

function tabBar(items, active) {
  return `<div class="growth-tabs" style="margin:0">${items.map(([k, label, href]) =>
    `<a class="btn sm ${k === active ? "solid" : ""}" href="${href}">${label}</a>`).join("")}</div>`;
}

function practiceTabs(active) {
  return tabBar([["projects", "项目", "#/projects"], ["labs", "实验", "#/labs"],
    ["battle", "刷题", "#/battle"]], active);
}

function jobTabs(active) {
  return tabBar([["plaza", "岗位广场", "#/jobs"], ["recommend", "求职推荐", "#/jobs/recommend"],
                 ["apps", "求职申请", "#/jobs/apps"]], active);
}

function resTabs(active) {
  return tabBar([["resources", "资源", "#/resources"], ["community", "社区", "#/community"]], active);
}

/* ---------------- 站内消息 ---------------- */

async function taskSubmitModal(taskId, title, done) {
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:17px">提交作业</b>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <div class="small muted" style="margin-bottom:10px">${esc(title || "")}</div>
      <textarea class="textarea" id="ts-content" rows="4" placeholder="写下完成情况 / 说明"></textarea>
      <div class="row" style="gap:8px;margin-top:10px;align-items:center">
        <input type="file" id="ts-file" class="input" accept="image/*,video/*,.pdf,.ppt,.pptx,.doc,.docx,.zip">
        <span class="tiny muted" id="ts-hint">支持图片、视频、文档</span>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:14px">
        <button class="btn solid" id="ts-save">提交</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
  let file = null;
  $("#ts-file", mask).onchange = (e) => {
    file = e.target.files[0] || null;
    $("#ts-hint", mask).textContent = file ? "已选择：" + file.name : "支持图片、视频、文档";
  };
  $("#ts-save", mask).onclick = async () => {
    const content = $("#ts-content", mask).value.trim();
    if (!content && !file) { toast("请填写说明或选择文件", true); return; }
    try {
      let attachment_url = "", attachment_name = "";
      if (file) {
        const fd = new FormData(); fd.append("file", file);
        const r = await fetch("/api/uploads", { method: "POST", headers: { Authorization: "Bearer " + S.token }, body: fd });
        const j = await r.json();
        if (!r.ok) throw new Error(j.detail || "上传失败");
        attachment_url = j.url; attachment_name = file.name;
      }
      await api(`/api/messages/tasks/${taskId}/submit`, { method: "POST", body: {
        content, attachment_url, attachment_name } });
      close();
      toast("作业已提交");
      if (done) done();
    } catch (e) { toast(e.message, true); }
  };
}

function msgBadge(n) {
  const b = $("#msg-badge");
  if (!b) return;
  b.hidden = !n;
  b.textContent = n > 99 ? "99+" : n;
}

async function msgRefreshUnread() {
  if (!S.user) return;
  try { const d = await api("/api/messages/unread"); msgBadge(d.unread); } catch (e) {}
}

document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-hr]");
  if (!b) return;
  e.preventDefault();
  e.stopPropagation();
  const id = +b.dataset.hr;
  if (id) messagesModal(id);
  else toast("该岗位暂未关联企业联系人", true);
}, true);

function initMessages() {
  const btn = $("#msg-btn");
  if (!btn || !S.user) return;
  btn.onclick = () => messagesModal();
  msgRefreshUnread();
}

async function messagesModal(peerId) {
  const [d, rem] = await Promise.all([
    api("/api/messages/contacts"),
    api("/api/messages/reminders"),
  ]);
  const role = S.user ? S.user.role : "";
  const groups = role === "teacher"
    ? { a: "student", la: "学生", b: "hr", lb: "企业" }
    : role === "hr"
      ? { a: "teacher", la: "老师", b: "student", lb: "学生" }
      : { a: "teacher", la: "老师", b: "hr", lb: "企业" };

  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:18px">消息</b>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <div class="growth-tabs" style="margin-bottom:12px">
        <button class="btn sm solid" data-mtab="study">学习提醒${rem.count ? `（${rem.count}）` : ""}</button>
        <button class="btn sm" data-mtab="a">${groups.la}</button>
        <button class="btn sm" data-mtab="b">${groups.lb}</button>
      </div>
      <div id="msg-body"></div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);

  const body = $("#msg-body", mask);

  const studyView = async () => {
    let subs = { items: [] };
    try { subs = await api("/api/messages/tasks/submissions/mine"); } catch (e) {}
    body.innerHTML = `
      <div class="grid g2">
        <div class="card tight">
          <b>待办任务</b>
          <div style="margin-top:8px">
            ${rem.tasks.map((t) => `
              <div class="between" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
                <div><b class="small">${t.overdue ? '<span class="tag red">逾期</span> ' : ""}${esc(t.title)}</b>
                  <div class="tiny muted">第 ${t.week_no} 周${t.due_date ? " · 截止 " + esc(t.due_date) : ""}</div></div>
                <button class="btn sm" data-go-task="${t.course_id || ""}">去学习</button>
              </div>`).join("") || '<div class="empty">暂无待办，去「学习目标」生成计划</div>'}
          </div>
        </div>
        <div class="card tight">
          <b>进行中的课程</b>
          <div style="margin-top:8px">
            ${rem.courses.map((c) => `
              <div class="between" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
                <div><b class="small">${esc(c.title)}</b>
                  <div class="mini-bar" style="margin-top:5px"><i style="width:${c.progress}%"></i></div></div>
                <div class="row" style="gap:8px;align-items:center">
                  <span class="tiny muted">${c.progress}%</span>
                  <button class="btn sm" data-go-course="${c.course_id}">继续</button>
                </div>
              </div>`).join("") || '<div class="empty">还没有进行中的课程</div>'}
          </div>
        </div>
        <div class="card tight" style="grid-column:1 / -1">
          <b>老师发布的学习任务</b>
          <div style="margin-top:8px">
              ${(rem.teacher_tasks || []).map((t) => {
                const sub = subs.items.find((x) => x.task_id === t.id);
                const left = (() => {
                  if (!t.due_date) return "无截止";
                  const ms = new Date(t.due_date + "T23:59:59").getTime() - Date.now();
                  if (ms <= 0) return "已截止";
                  const h = Math.floor(ms / 3600000);
                  return h >= 24 ? `剩 ${Math.ceil(h / 24)} 天` : `剩 ${h} 小时`;
                })();
                const isStudent = S.user && S.user.role === "student";
                return `<div class="between" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
                <div><b class="small">${t.overdue ? '<span class="tag red">逾期</span> ' : ""}${esc(t.title)}</b>
                  <div class="tiny muted">${esc(t.teacher)}${t.due_date ? " · 截止 " + esc(t.due_date) : ""}${t.points ? " · " + t.points + " 积分" : ""}</div>
                  ${t.description ? `<div class="small muted" style="margin-top:2px">${esc(t.description)}</div>` : ""}
                </div>
                ${!isStudent ? `<span class="tag ${left === "已截止" ? "red" : "line"}">已布置 · ${esc(left)}</span>`
                  : sub ? `<a class="btn sm" href="#/assignment/${t.id}">查看提交</a>`
                  : `<a class="tag ${left === "已截止" ? "red" : "line"}" style="text-decoration:none" href="#/assignment/${t.id}">${esc(left)} · 去提交</a>`}
              </div>`; }).join("") || '<div class="empty">老师还没有布置任务</div>'}
          </div>
        </div>
      </div>
      <div class="tiny muted" style="margin-top:8px">加入课堂/课程后，待办任务和进度会在这里提醒你。</div>`;
    $$("[data-go-course]", body).forEach((b) => b.onclick = () => { close(); location.hash = "#/course/" + b.dataset.goCourse; });
    $$('a[href^="#/assignment/"]', body).forEach((a) => a.onclick = () => { close(); });
    $$("[data-go-task]", body).forEach((b) => b.onclick = () => {
      close();
      location.hash = b.dataset.goTask ? "#/course/" + b.dataset.goTask : "#/path";
    });
  };

  const chatView = (peerRole, focusId = 0) => {
    const peers = d.items.filter((x) => x.role === peerRole);
    body.innerHTML = `
      <div class="msg-layout">
        <aside class="msg-list" id="msg-list">
          ${peers.map((c) => `
            <div class="msg-item" data-peer="${c.id}">
              <div class="between"><b class="small">${esc(c.name)}</b>
                ${c.unread ? `<span class="tag red">${c.unread}</span>` : ""}</div>
              <div class="tiny muted">${esc(c.role_label)}${c.org ? " · " + esc(c.org) : ""}</div>
              <div class="tiny muted" style="margin-top:2px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(c.last || "开始对话")}</div>
            </div>`).join("") || `<div class="empty">暂无${esc(peers.length ? "" : "可联系人")}</div>`}
        </aside>
        <section class="msg-main" id="msg-main">
          <div class="empty">选择左侧联系人开始聊天</div>
        </section>
      </div>`;
    const openChat = async (id) => {
      body.querySelectorAll(".msg-item").forEach((x) => x.classList.toggle("on", +x.dataset.peer === id));
      const box = $("#msg-main", body);
      try {
        const h = await api("/api/messages/" + id);
        box.innerHTML = `
          <div class="between" style="padding-bottom:8px;border-bottom:1px solid var(--line)">
            <b>${esc(h.peer.name)}</b>
            <span class="tiny muted">${esc(h.peer.role_label)}${h.peer.org ? " · " + esc(h.peer.org) : ""}</span>
          </div>
          <div class="msg-history" id="msg-history">
            ${h.messages.map((m) => `<div class="msg-bubble ${m.mine ? "mine" : "other"}">
              ${m.attachment_url ? (m.attachment_kind === "image"
                ? `<img class="msg-img" src="${esc(m.attachment_url)}" alt="">`
                : m.attachment_kind === "video"
                  ? `<video class="msg-video" src="${esc(m.attachment_url)}" controls></video>`
                  : `<a class="msg-file" href="${esc(m.attachment_url)}" target="_blank">📎 ${esc(m.attachment_name || "附件")}</a>`) : ""}
              <div>${esc(m.content)}</div>
              <div class="msg-time">${esc(m.time)}</div>
            </div>`).join("") || '<div class="empty">还没有消息，打个招呼吧</div>'}
          </div>
          <div class="msg-composer">
            <label class="msg-attach" title="发送图片/视频/文件">📎
              <input type="file" id="msg-file" hidden accept="image/*,video/*,.pdf,.ppt,.pptx,.doc,.docx,.zip">
            </label>
            <input class="input" id="msg-input" placeholder="输入消息，回车发送">
            <button class="btn solid" id="msg-send">发送</button>
          </div>`;
        const hist = $("#msg-history", body);
        hist.scrollTop = hist.scrollHeight;
        let attach = null;
        const fileInput = $("#msg-file", body);
        const input = $("#msg-input", body);
        fileInput.onchange = async () => {
          const f = fileInput.files[0];
          if (!f) return;
          const fd = new FormData();
          fd.append("file", f);
          try {
            const r = await fetch("/api/uploads", { method: "POST", headers: { Authorization: "Bearer " + S.token }, body: fd });
            const j = await r.json();
            if (!r.ok) throw new Error(j.detail || "上传失败");
            const kind = /^image\//.test(f.type) ? "image" : /^video\//.test(f.type) ? "video" : "file";
            attach = { url: j.url, name: f.name, kind };
            input.placeholder = "已选择：" + f.name + "，点发送";
            input.focus();
          } catch (e) { toast(e.message, true); fileInput.value = ""; }
        };
        const send = async () => {
          const text = input.value.trim();
          if (!text && !attach) return;
          try {
            await api(`/api/messages/${id}`, { method: "POST", body: {
              content: text,
              attachment_url: attach ? attach.url : "",
              attachment_name: attach ? attach.name : "",
              attachment_kind: attach ? attach.kind : "" } });
            input.value = "";
            input.placeholder = "输入消息，回车发送";
            attach = null;
            fileInput.value = "";
            await openChat(id);
            msgRefreshUnread();
          } catch (e) { toast(e.message, true); }
        };
        $("#msg-send", body).onclick = send;
        input.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); send(); } };
        input.focus();
        msgRefreshUnread();
      } catch (e) { box.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
    };
    body.querySelectorAll(".msg-item").forEach((el) => el.onclick = () => openChat(+el.dataset.peer));
    const target = focusId ? body.querySelector(`.msg-item[data-peer="${focusId}"]`) : body.querySelector(".msg-item");
    if (target) openChat(+target.dataset.peer);
  };

  const show = (tab) => {
    mask.querySelectorAll("[data-mtab]").forEach((b) => b.classList.toggle("solid", b.dataset.mtab === tab));
    if (tab === "study") studyView();
    else if (tab === "a") chatView(groups.a, +peerId || 0);
    else chatView(groups.b, +peerId || 0);
  };
  mask.querySelectorAll("[data-mtab]").forEach((b) => b.onclick = () => show(b.dataset.mtab));
  let startTab = "study";
  if (peerId) {
    const pc = d.items.find((x) => x.id === +peerId);
    if (pc && pc.role === groups.b) startTab = "b";
    else if (pc) startTab = "a";
  }
  show(startTab);
}

function layout(active, body) {
  $("#app").innerHTML = header(active) + `<main class="page">${body}</main>` + footer();
  ensureAgent();
  wireAgent();
  initMessages();
  const lb = $("#login-btn"); if (lb) lb.onclick = () => loginModal();
  const lo = $("#logout-btn"); if (lo) lo.onclick = () => logout();
  const chip = $("#user-chip"), menu = $("#user-menu");
  if (chip && menu) {
    chip.onclick = (e) => { e.stopPropagation(); menu.classList.toggle("open"); };
    menu.querySelectorAll("a").forEach((a) => a.onclick = () => menu.classList.remove("open"));
    document.addEventListener("click", function closeMenu(ev) {
      if (!menu.contains(ev.target) && !chip.contains(ev.target)) {
        menu.classList.remove("open");
        document.removeEventListener("click", closeMenu);
      }
    });
  }
  const q = $("#top-q");
  if (q) q.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      S.filter.q = q.value.trim();
      location.hash = "#/courses";
      if (location.hash === "#/courses") render();
    }
  });
}

/* ---------------- 路由 ---------------- */
async function render() {
  if (!S.user && S.token) {
    try { S.user = await api("/api/auth/me"); }
    catch (e) {
      if (e.status === 401) { S.token = ""; localStorage.removeItem("kp_token"); }
      /* 网络错误时保留登录态，等用户启动服务后刷新 */
    }
  }
  const raw = (location.hash.replace(/^#\/?/, "") || "home").split("?")[0];
  const parts = raw.split("/");
  const view = parts[0] || "home";
  try {
    if (view === "home") await viewHome();
    else if (view === "courses") await viewCourses();
    else if (view === "course") await viewCourse(+parts[1]);
    else if (view === "lesson") await viewLesson(+parts[1]);
    else if (view === "competencies") await viewCompetencies();
    else if (view === "matrix") { location.hash = "#/workbench"; }
    else if (view === "milestones") await viewMilestones();
    else if (view === "jobs") await viewJobs(parts[1]);
    else if (view === "resources") await viewResources();
    else if (view === "community") await viewCommunity();
    else if (view === "topic") await viewTopic(+parts[1]);
    else if (view === "goals") await viewGoals();
   else if (view === "assignment") await viewAssignment(+parts[1]);
   else if (view === "classroom") await viewClassroom(+parts[1]);
    else if (view === "applications") { location.hash = "#/career/apps"; }
    else if (view === "chain") await viewChain();
    else if (view === "career") { location.hash = "#/jobs/recommend"; }
    else if (view === "interview") await viewInterview();
    else if (view === "hardware") await viewHardware();
    else if (view === "netsandbox") await viewNetSandbox();
    else if (view === "labs") await viewLabs();
    else if (view === "labtasks") await viewLabTasks(parts[1]);
    else if (view === "corg") await viewCorgSandbox();
    else if (view === "hwlab") await viewHwSandbox();
    else if (view === "practice") { location.hash = "#/projects"; }
    else if (view === "battle") await viewBattle(parts[1]);
    else if (view === "sandbox") await viewSandbox(parts[1]);
    else if (view === "projects") await viewProjects(parts[1]);
    else if (view === "evidence") { location.hash = "#/workbench"; }
    else if (view === "profile") await viewProfile();
    else if (view === "workbench") await viewWorkbench();
    else if (view === "path") await viewPath();
    else { location.hash = "#/home"; }
  } catch (e) {
    layout("", `<div class="empty"><span class="ico">!</span>${esc(e.message)}</div>`);
  }
  window.scrollTo(0, 0);
}

/* 能力贡献：用人话展示（按学科汇总 + 具体能力名） */
function contribTags(cs, n = 2) {
  return cs.slice(0, n).map((x) => {
    const t = x.title.length > 12 ? x.title.slice(0, 12) + "…" : x.title;
    return `<span class="tag red" title="${esc(x.title)} +${x.weight} 分">${esc(t)} +${x.weight}</span>`;
  }).join(" ");
}
function contribSummary(cs) {
  const m = {};
  cs.forEach((x) => {
    const k = x.discipline || x.domain || "综合";
    m[k] = (m[k] || 0) + x.weight;
  });
  return Object.entries(m).sort((a, b) => b[1] - a[1])
    .map(([k, v]) => `${k} +${v}`).join(" · ");
}

/* ---------------- 雷达 ---------------- */
function radarSvg(items) {
  const domains = [...new Set(items.map((i) => i.domain))];
  const avg = domains.map((d) => {
    const g = items.filter((i) => i.domain === d);
    return Math.round(g.reduce((s, i) => s + i.score, 0) / g.length);
  });
  const cx = 160, cy = 140, R = 96, n = domains.length;
  const pt = (i, r) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
    return [cx + Math.cos(a) * r * R / 100, cy + Math.sin(a) * r * R / 100];
  };
  const rings = [25, 50, 75, 100].map((p) => {
    const pts = domains.map((_, i) => pt(i, p).join(",")).join(" ");
    return `<polygon points="${pts}" fill="none" stroke="#eee" stroke-dasharray="2 3"/>`;
  }).join("");
  const axes = domains.map((_, i) => {
    const [x, y] = pt(i, 100);
    return `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="#eee"/>`;
  }).join("");
  const poly = avg.map((v, i) => pt(i, v).join(",")).join(" ");
  const dots = avg.map((v, i) => {
    const [x, y] = pt(i, v);
    return `<circle cx="${x}" cy="${y}" r="3" fill="#c7000b"/>`;
  }).join("");
  const labels = domains.map((d, i) => {
    const [x, y] = pt(i, 122);
    const isTop = avg[i] === Math.max(...avg) && avg[i] > 0;
    return `<text x="${x}" y="${y}" text-anchor="middle" font-size="10.5"
      fill="${isTop ? "#c7000b" : "#6b6b6b"}" font-weight="${isTop ? 700 : 400}">${esc(d)}</text>`;
  }).join("");
  const overall = Math.round(avg.reduce((s, v) => s + v, 0) / (avg.length || 1));
  return `<svg viewBox="0 0 320 300" width="100%" style="max-width:330px">
    ${rings}${axes}
    <polygon points="${poly}" fill="rgba(199,0,11,.10)" stroke="#c7000b" stroke-width="1.6"/>
    ${dots}${labels}
    <text x="${cx}" y="${cy - 4}" text-anchor="middle" font-size="11" fill="#6b6b6b">平均</text>
    <text x="${cx}" y="${cy + 12}" text-anchor="middle" font-size="15" fill="#c7000b" font-weight="700">${overall}</text>
  </svg>`;
}

/* ---------------- 能力矩阵（雷达的补充：逐项看强弱） ---------------- */
function matrixHtml(items) {
  const discs = ["软件", "AI", "硬件", "系统云"];
  const lowest = items.slice().sort((a, b) => a.score - b.score).slice(0, 2)
    .map((x) => x.code);
  const cell = (x) => {
    const a = Math.min(1, Math.max(0.06, x.score / 100));
    const bg = `rgba(199,0,11,${a.toFixed(2)})`;
    const color = x.score >= 55 ? "#fff" : "var(--ink)";
    const next = lowest.includes(x.code);
    return `<div title="${esc(x.title)} · ${x.score} 分${next ? " · 建议优先补" : ""}"
      style="border:1px solid ${next ? "var(--red)" : "transparent"};border-style:${next ? "dashed" : "solid"};
      background:${bg};color:${color};border-radius:4px;padding:6px 7px;font-size:10.5px;line-height:1.35;min-height:38px">
      <b style="font-size:11.5px">${x.score}</b>
      <div style="opacity:.92">${esc((x.title || "").replace(/[（(].*?[)）]/g, "").slice(0, 4))}</div>
    </div>`;
  };
  return `
    <div style="margin-top:14px;border-top:1px dashed var(--line);padding-top:12px">
      <div class="between"><b class="small">能力矩阵</b><span class="tiny muted">每格 = 一项能力，颜色越深分越高</span></div>
      <div style="display:flex;flex-direction:column;gap:8px;margin-top:8px">
        ${discs.map((d) => {
          const g = items.filter((x) => x.discipline === d);
          if (!g.length) return "";
          return `<div style="display:grid;grid-template-columns:46px 1fr;gap:8px;align-items:center">
            <span class="tiny muted">${esc(d)}</span>
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(52px,1fr));gap:5px">
              ${g.map(cell).join("")}
            </div></div>`;
        }).join("")}
      </div>
      <div class="row" style="gap:12px;margin-top:10px;flex-wrap:wrap;font-size:11px;color:var(--muted)">
        <span><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:rgba(199,0,11,.85);vertical-align:-1px"></i> 已点亮（≥40）</span>
        <span><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:rgba(199,0,11,.35);vertical-align:-1px"></i> 接近（20–39）</span>
        <span><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:#f1f1f1;vertical-align:-1px"></i> 未开始（&lt;20）</span>
        <span><i style="display:inline-block;width:10px;height:10px;border:1px dashed var(--red);vertical-align:-1px"></i> 建议优先补</span>
      </div>
    </div>`;
}

/* ---------------- 首页 ---------------- */
async function viewHome() {
  const [courses, comps, ms, jobs, res] = await Promise.all([
    api("/api/courses"),
    api("/api/competencies"),
    api("/api/milestones"),
    api("/api/jobs"),
    api("/api/resources"),
  ]);
  const domains = comps.domains;
  const hot = courses.items.slice(0, 6);
  const courseCard = (c) => `
    <article class="course" data-course="${c.id}">
      <div class="top" style="background:linear-gradient(135deg,${c.color_from || "#c7000b"},${c.color_to || "#8a0007"})">
        <span class="em">${c.emoji || "▤"}</span>
        <span class="kind">${esc(c.kind)}</span>
      </div>
      <div class="body">
        <h3>${esc(c.title)}</h3>
        <div class="sub">${esc(c.subtitle || "")}</div>
        <div>${contribTags(c.contributions, 2)}</div>
        <div class="tiny muted" style="margin-top:2px">学完预计：${contribSummary(c.contributions)}</div>
        <div class="foot"><span>${c.lesson_count} 节 · ${c.hours} 课时</span>
          <span>${esc(c.domain)}</span></div>
      </div>
    </article>`;
  layout("home", `
    <section class="hero2">
      <div class="inner">
        <div>
          <h1>以能力为尺，培养<br><em>鲲鹏生态</em>可用之才</h1>
          <p class="lead">${comps.stats.total} 个能力项、${courses.items.length} 门课程、${ms.items.length} 项岗位方向。
            学完一门课就能获得可追溯的能力证据，系统按岗位要求算出你还差什么、先学哪门、几周能到；
            软件、AI、硬件、系统云四条线，支持主学科深度 + 辅学科广度。</p>
          <div class="cta">
            <button class="btn solid" id="start-beginner">我零基础，从入门开始</button>
            <button class="btn" id="start-foundation">我有基础，直接进阶</button>
            <a class="btn" href="#/path" id="hero-path">生成学习路径</a>
          </div>
          <div class="hero2-stats">
            <div><b>${comps.stats.total}</b><span>能力项</span></div>
            <div><b>${courses.items.length}</b><span>门课程</span></div>
            <div><b>${ms.items.length}</b><span>项岗位方向</span></div>
            <div><b>${jobs.stats.total}</b><span>个岗位</span></div>
          </div>
        </div>
        <div class="hero-art">
          <h3>${S.user ? "能力雷达" : "能力雷达（示例）"}</h3>
          ${S.user ? "" : '<div class="sub">登录后显示你的真实分数</div>'}
          ${radarSvg(comps.items)}
          <div class="art-foot"><span>满分 100</span><span>${S.user ? "数据来自你的能力证据" : "数据来自能力证据"}</span></div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="section-head"><div><h2>按学科培养多领域能力</h2>
        <p>软件、AI、硬件、系统云四条线；主学科求深度，辅学科求广度</p></div>
        <a href="#/profile">设置我的方向 →</a></div>
      <div class="grid g4">
        ${(comps.disciplines || []).map((x) => `
          <div class="domain" data-disc="${esc(x.code)}">
            <b>${esc(x.code)}</b>
            <p>${x.count} 个能力项 · 平均 ${x.avg} 分</p>
            <div class="cnt">看该学科课程 →</div>
          </div>`).join("")}
      </div>
    </section>

    <section class="section">
      <div class="section-head"><div><h2>按方向看能力</h2>
        <p>每个方向由若干能力项组成，能力项之间还有前置依赖</p></div>
        <a href="#/competencies">全部能力项 →</a></div>
      <div class="domain-grid">
        ${domains.map((d) => `
          <div class="domain" data-domain="${esc(d.code)}">
            <span class="em">${esc(d.emoji)}</span>
            <b>${esc(d.name)}</b>
            <p>${d.count} 个能力项</p>
            <div class="cnt">平均 ${d.avg} 分</div>
          </div>`).join("")}
      </div>
    </section>

    <section class="section">
      <div class="section-head"><div><h2>热门课程</h2><p>课程是能力的来源，每门课标注贡献哪些能力项</p></div>
        <a href="#/courses">全部课程 →</a></div>
      <div class="course-grid">${hot.map(courseCard).join("")}</div>
    </section>

    <section class="section">
      <div class="section-head"><div><h2>岗位方向</h2><p>一组能力项达到阈值即达成，可生成达标路径</p></div>
        <a href="#/milestones">全部岗位方向 →</a></div>
      <div class="grid g2">
        ${ms.items.slice(0, 2).map((m) => `
          <div class="ms">
            <div class="between">
              <div><span class="tag ${m.achieved ? "red" : "line"}">${m.achieved ? "已达成" : esc(m.level)}</span>
                <h3 style="margin:8px 0 2px">${esc(m.emoji)} ${esc(m.title)}</h3>
                <div class="tiny muted">${esc(m.cert_hint || "")}</div></div>
              <b style="font-size:20px">${m.progress}%</b>
            </div>
            <p class="small muted" style="margin:0">${esc(m.description || "")}</p>
            <div>${m.requirements.map((r) => `<span class="tag line">${esc(r.code)} ${r.required}</span>`).join(" ")}</div>
          </div>`).join("")}
      </div>
    </section>

    <section class="section">
      <div class="section-head"><div><h2>岗位要求 → 能力差距</h2><p>投递前先看差几项，差的能力直接对应课程</p></div>
        <a href="#/jobs">全部岗位 →</a></div>
      <div class="grid" style="gap:12px">
        ${jobs.items.slice(0, 3).map((j) => `
          <div class="job" data-job="${j.id}">
            <div class="match-ring" style="--p:${j.match}"><span>${j.match}%</span></div>
            <div class="grow">
              <div class="between"><h3>${esc(j.title)}</h3>
                <span class="salary">${j.salary_min}-${j.salary_max}K</span></div>
              <div class="small muted">${esc(j.company)} · ${esc(j.city)} · ${esc(j.education)}</div>
              <div class="row" style="margin-top:6px;flex-wrap:wrap">
                ${j.tags.slice(0, 3).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}
                <span class="tag line">要求 ${j.required} 项能力</span>
              </div>
              <div class="row" style="margin-top:8px">
                <button class="btn sm" data-hr="${j.hr_id || 0}">联系 HR</button>
              </div>
            </div>
          </div>`).join("")}
      </div>
    </section>

    <section class="section">
      <div class="section-head"><div><h2>学习资源</h2><p>语法速查、官方文档、开源仓库与体系课程，按能力项挂载</p></div>
        <a href="#/resources">全部资源 →</a></div>
      <div class="grid g4">
        ${res.kinds.map((k) => `
          <div class="card tight">
            <div class="between"><b>${esc(k.label)}</b><span class="tag line">${k.count}</span></div>
            <div class="tiny muted" style="margin-top:6px">按能力项挂载</div>
          </div>`).join("")}
      </div>
    </section>
  `);
  const hp = $("#hero-path");
  if (hp) hp.onclick = (e) => { if (!S.user) { e.preventDefault(); needLogin(); } };
  $("#start-beginner").onclick = () => {
    S.filter.level = "入门"; S.filter.discipline = "";
    location.hash = "#/courses"; if (location.hash === "#/courses") render();
  };
  $("#start-foundation").onclick = () => {
    S.filter.level = "进阶"; S.filter.discipline = "";
    location.hash = "#/courses"; if (location.hash === "#/courses") render();
  };
  $$("[data-disc]").forEach((el) => el.onclick = () => {
    S.filter.discipline = el.dataset.disc; S.filter.level = "";
    location.hash = "#/courses"; if (location.hash === "#/courses") render();
  });
  $$("[data-course]").forEach((el) => el.onclick = () => { location.hash = "#/course/" + el.dataset.course; });
  $$("[data-job]").forEach((el) => el.onclick = () => jobModal(+el.dataset.job));
  $$("[data-hr]").forEach((b) => b.onclick = (e) => {
    e.stopPropagation();
    if (+b.dataset.hr) messagesModal(+b.dataset.hr);
    else toast("该岗位暂未关联企业联系人", true);
  });
  $$("[data-domain]").forEach((el) => el.onclick = () => {
    S.filter.domain = el.dataset.domain; location.hash = "#/competencies";
  });
}

/* ---------------- 课程 ---------------- */


async function courseJoinModal() {
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:17px">添加课程</b>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <p class="small muted" style="margin:0 0 10px">输入老师提供的课程代码（如 K-C1），加入后即可学习并计入能力档案；也可以直接在搜索框输入课程代码查找。</p>
      <div class="row" style="gap:8px">
        <input class="input" id="cj-code" placeholder="课程代码，如 K-C1" style="flex:1">
        <button class="btn" id="cj-paste" title="粘贴课程代码">粘贴</button>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:14px">
        <button class="btn solid" id="cj-add">加入课程</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
  const input = $("#cj-code", mask);
  $("#cj-paste", mask).onclick = async () => {
    try {
      const text = (await navigator.clipboard.readText()).trim();
      if (!text) { toast("剪贴板是空的", true); return; }
      input.value = text;
      toast("已粘贴：" + text);
      input.focus();
    } catch (e) {
      toast("无法读取剪贴板，请在输入框手动粘贴", true);
      input.focus();
    }
  };
  const join = async () => {
    const code = input.value.trim();
    if (!code) { toast("请输入课程代码", true); return; }
    try {
      const r = await api("/api/courses/join", { method: "POST", body: { code } });
      close();
      toast(r.already ? "你已经在学这门课" : `已加入《${r.title}》`);
      render();
    } catch (e) { toast(e.message, true); }
  };
  $("#cj-add", mask).onclick = join;
  input.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); join(); } };
  input.focus();
}

async function viewCourses() {
  const params = new URLSearchParams();
  if (S.filter.domain) params.set("domain", S.filter.domain);
  if (S.filter.q) params.set("q", S.filter.q);
  const d = await api("/api/courses" + (params.toString() ? "?" + params : ""));
  const items = S.courseMine ? d.items.filter((c) => c.enrolled) : d.items;
  const cards = items.map((c) => `
    <article class="course" data-course="${c.id}">
      <div class="top" style="background:linear-gradient(135deg,${c.color_from || "#c7000b"},${c.color_to || "#8a0007"})">
        <span class="em">${c.emoji || "▤"}</span>
        <span class="kind">${esc(c.kind)}</span>
      </div>
      <div class="body">
        <h3>${esc(c.title)}</h3>
        <div class="sub">${esc(c.subtitle || "")}</div>
        <div>${contribTags(c.contributions, 3)}</div>
        <div class="tiny muted" style="margin-top:2px">学完预计：${contribSummary(c.contributions)}</div>
        <div class="foot"><span>${c.lesson_count} 节 · ${c.hours} 课时</span>
          <span>${c.progress != null ? "已学 " + c.progress + "%" : esc(c.domain)}</span></div>
        <div class="row" style="margin-top:8px">
          ${!S.user ? '<button class="btn sm" data-login>登录后加入</button>'
            : c.enrolled ? `<button class="btn sm solid" data-go-course="${c.id}">继续学习</button>`
              : `<button class="btn sm solid" data-enroll="${c.id}">加入课程</button>`}
        </div>
      </div>
    </article>`).join("");
  layout("courses", `
    <div class="section-head" style="margin-top:0"><div><h2>课程资源</h2>
      <p>共 ${d.items.length} 门课程，完成整门课即生成对应的能力证据</p>
      <p class="tiny muted" style="margin-top:4px">
        红色标签 = 学完这门课能提升的能力（+N 分）；下方「学完预计」是按学科汇总的提分，例如 软件 +80
      </p></div>
      <div class="row" style="gap:8px;align-items:center">
        <button class="btn solid" id="crs-add">＋ 添加课程</button>
        <button class="btn ${S.courseMine ? "solid" : ""}" id="crs-mine">我的课程</button>
      </div></div>
    <div class="card tight" style="margin-bottom:18px">
      <div class="row" style="flex-wrap:wrap;gap:6px;align-items:center">
        <span class="small muted filter-label">课程</span>
        ${["", ...d.domains.map((x) => x.code)].map((code) =>
          `<button class="btn sm ${S.filter.domain === code ? "solid" : ""}" data-dom="${esc(code)}">${code || "全部"}</button>`).join("")}
        <div class="grow"></div>
        <input class="input" id="crs-q" value="${esc(S.filter.q || "")}" placeholder="搜索课程名称 / 代码" style="width:220px">
        <button class="btn sm" id="crs-search">搜索</button>
      </div>
    </div>
    <div class="course-grid">${cards || '<div class="empty">没有匹配课程</div>'}</div>
  `);
  $$("[data-dom]").forEach((b) => b.onclick = () => { S.filter.domain = b.dataset.dom; render(); });
  const q = $("#crs-q");
  const cs = $("#crs-search");
  if (cs) cs.onclick = () => { S.filter.q = q.value.trim(); S.courseMine = false; render(); };
  if (q) q.onkeydown = (e) => {
    if (e.key === "Enter") { e.preventDefault(); S.filter.q = q.value.trim(); S.courseMine = false; render(); }
  };
  const addBtn = $("#crs-add");
  if (addBtn) addBtn.onclick = () => courseJoinModal();
  const cm = $("#crs-mine");
  if (cm) cm.onclick = () => { S.courseMine = !S.courseMine; render(); };
  $$("[data-go-course]").forEach((b) => b.onclick = (e) => { e.stopPropagation(); location.hash = "#/course/" + b.dataset.goCourse; });
  $$("[data-enroll]").forEach((b) => b.onclick = async (e) => {
    e.stopPropagation();
    try {
      await api(`/api/courses/${b.dataset.enroll}/enroll`, { method: "POST" });
      toast("已加入课程");
      render();
    } catch (err) { toast(err.message, true); }
  });
  $$("[data-course]").forEach((el) => el.onclick = () => { location.hash = "#/course/" + el.dataset.course; });
}

async function viewCourse(id) {
  const d = await api("/api/courses/" + id);
  const c = d.course;
  let ai = null;
  if (S.user) { try { ai = await api("/api/ai/course/" + id); } catch (e) { ai = null; } }
  const chapters = d.chapters.map((ch, i) => `
    <div class="card tight" style="margin-bottom:10px">
      <div class="between"><b>第 ${i + 1} 章 · ${esc(ch.title)}</b>
        <span class="small muted">${ch.lessons.length} 节</span></div>
      ${ch.summary ? `<div class="small muted" style="margin:2px 0 6px">${esc(ch.summary)}</div>` : ""}
      ${ch.lessons.map((ls) => `
        <div class="row" style="padding:7px 0;border-bottom:1px solid #f2f2f2;cursor:pointer" data-lesson="${ls.id}">
          <span class="tag line" style="min-width:44px;justify-content:center">${ls.kind === "lab" ? "实验" : ls.kind === "quiz" ? "自测" : "视频"}</span>
          <span class="grow small">${esc(ls.title)}</span>
          <span class="tiny muted">${ls.duration_min} 分钟</span>
        </div>`).join("")}
    </div>`).join("");
  layout("courses", `
    <div class="small muted" style="margin-bottom:10px"><a href="#/courses">课程资源</a> / 课程详情</div>
    <div class="grid g2" style="align-items:start">
      <div class="card">
        <div class="row" style="gap:8px;margin-bottom:8px">
          <span class="tag red">${esc(c.domain)}</span><span class="tag line">${esc(c.kind)}</span>
          <span class="tag line">${c.hours} 课时</span>
          <span class="tag line">${d.learners || 0} 人在学</span>
          <span class="tag line">${esc(c.course_level || "")}</span>
        </div>
        <h1 style="margin:0 0 6px;font-size:24px">${esc(c.emoji)} ${esc(c.title)}</h1>
        <p class="muted" style="margin:0 0 14px">${esc(c.subtitle || "")}</p>
        <p class="small" style="color:var(--ink-2)">${esc(c.summary || "")}</p>
        ${c.outcomes ? `<div class="small" style="margin-top:8px"><b>学完你能：</b>${esc(c.outcomes)}</div>` : ""}
        ${ai ? `<div class="quiz-explain" style="margin:10px 0">
          <b class="small">AI 课程导读</b>
          <div class="small" style="margin-top:6px">${esc(ai.intro)}</div>
          <div class="tiny muted" style="margin-top:6px">${esc(ai.advice)}</div>
        </div>` : ""}
        <hr class="hr">
        <b class="small">这门课贡献哪些能力</b>
        <div style="margin-top:8px">
          ${c.contributions.map((x) => `
            <div class="between" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <span class="small">${esc(x.title)}</span>
              <span class="tag red">+${x.weight}</span>
            </div>`).join("")}
        </div>
        <div class="small muted" style="margin-top:12px">讲师：${esc(d.teacher.name || "-")} ${esc(d.teacher.major || "")}</div>
        <div class="row" style="margin-top:16px;flex-wrap:wrap">
          <a class="btn" href="#/classroom/${c.id}">进入课堂</a>
          ${d.enrolled
            ? `<button class="btn solid" id="go-learn">继续学习</button><span class="small muted">当前 ${d.progress}%</span>`
            : `<button class="btn solid" id="learn-now">开始学习</button>
               <button class="btn" id="enroll">加入课程</button>`}
        </div>
      </div>
      <div>
        <div class="section-head"><div><h2 style="font-size:17px">课程目录</h2>
          <p>完成整门课生成能力证据</p></div></div>
        ${chapters}
      </div>
    </div>
  `);
  $$("[data-lesson]").forEach((el) => el.onclick = () => {
    if (!S.user) { needLogin(); return; }
    location.hash = "#/lesson/" + el.dataset.lesson;
  });
  const firstLesson = () => (d.chapters.flatMap((ch) => ch.lessons)[0] || {}).id;
  const ln = $("#learn-now");
  if (ln) ln.onclick = () => {
    if (!S.user) { needLogin(); return; }
    const lid = firstLesson();
    if (!lid) { toast("课程还没有课时", true); return; }
    location.hash = "#/lesson/" + lid;
  };
  const en = $("#enroll");
  if (en) en.onclick = () => {
    if (!S.user) { needLogin(); return; }
    api("/api/courses/" + c.id + "/enroll", { method: "POST" })
      .then((r) => { toast("已选课"); location.hash = "#/lesson/" + r.last_lesson_id; })
      .catch((e) => toast(e.message, true));
  };
  const gl = $("#go-learn");
  if (gl) gl.onclick = () => { location.hash = "#/lesson/" + (d.last_lesson_id || ""); };
}

async function viewLesson(id) {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后开始学习</h3>
      <p>课时内容与学习进度需要登录后查看</p>
      <button class="btn solid" id="tip-login">登录</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const d = await api("/api/lessons/" + id);
  let quiz = null;
  try { quiz = await api(`/api/lessons/${id}/quiz`); } catch (e) { quiz = null; }
  let aiSum = null;
  try { aiSum = await api(`/api/ai/lesson/${id}`); } catch (e) { aiSum = null; }
  const outline = await api("/api/courses/" + d.course.id);
  const ol = outline.chapters.map((ch) => `
    <div class="tiny muted" style="margin:10px 4px 4px">${esc(ch.title)}</div>
    ${ch.lessons.map((ls) => `
      <div class="ol-item ${ls.id === d.lesson.id ? "on" : ""}" data-go="${ls.id}">
        <span style="width:14px">${ls.id === d.lesson.id ? "▸" : "·"}</span>
        <span class="grow">${esc(ls.title)}</span></div>`).join("")}`).join("");
  layout("courses", `
    <div class="small muted" style="margin-bottom:12px">
      <a href="#/courses">课程资源</a> / <a href="#/course/${d.course.id}">${esc(d.course.title)}</a> / 第 ${d.index} 节
    </div>
    <div class="learn">
      <aside class="card tight outline">
        <div class="between"><b class="small">课程目录</b><span class="small muted">${d.index}/${d.total}</span></div>
        ${ol}
      </aside>
      <div>
        <div class="paper">
          <div class="row" style="gap:8px;margin-bottom:10px;flex-wrap:wrap">
            <span class="tag red">${d.lesson.kind === "lab" ? "实验" : d.lesson.kind === "quiz" ? "自测" : "视频课"}</span>
            <span class="tag line">${d.lesson.duration_min} 分钟</span>
            ${d.contributions.map((x) => `<span class="tag">${esc(x.title)} +${x.weight}</span>`).join("")}
          </div>
          ${d.lesson.video_url ? `
          <div style="margin:12px 0">
            ${/\.(mp4|webm|mov)(\?|$)/i.test(d.lesson.video_url)
              ? `<video controls preload="metadata" style="width:100%;max-height:460px;background:#000;border-radius:6px" src="${esc(d.lesson.video_url)}"></video>`
              : `<div style="position:relative;padding-top:56.25%;border-radius:6px;overflow:hidden;background:#000">
                   <iframe src="${esc(d.lesson.video_url)}" allowfullscreen style="position:absolute;inset:0;width:100%;height:100%;border:0"></iframe>
                 </div>`}
            <div class="tiny muted" style="margin-top:6px">视频课 · 教师上传/外链</div>
          </div>` : ""}
          ${d.lesson.attachment_url ? `
          <div class="row" style="margin:10px 0;padding:10px 12px;background:#fafafa;border:1px solid var(--line);border-radius:4px">
            <span>📎 课件</span>
            <b class="small">${esc(d.lesson.attachment_name || "下载课件")}</b>
            <a class="btn sm" href="${esc(d.lesson.attachment_url)}" target="_blank" rel="noopener noreferrer" download="${esc(d.lesson.attachment_name || '')}">下载 / 在线看</a>
          </div>` : ""}
          ${aiSum ? `<div class="quiz-explain" style="margin:10px 0">
            <div class="between"><b class="small">AI 摘要</b><span class="tiny muted">自动提炼</span></div>
            <div class="small" style="margin-top:6px">${esc(aiSum.summary)}</div>
            <ul class="small" style="margin:6px 0 0 18px">${aiSum.points.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>
            <div class="tiny muted" style="margin-top:6px">${esc(aiSum.tip)}</div>
          </div>` : ""}
          <div class="reading">${md(d.lesson.content || "")}</div>
        </div>
        ${d.resources && d.resources.length ? `
        <div class="card tight" style="margin-top:12px">
          <div class="between"><b class="small">延伸阅读</b><span class="tiny muted">与本课能力项相关</span></div>
          ${d.resources.map((r) => `
            <div class="between small" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <span><span class="tag">${esc(r.provider)}</span> ${esc(r.title)}</span>
              <a class="btn sm" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">打开</a>
            </div>`).join("")}
        </div>` : ""}
        ${d.lesson.sandbox ? `<div class="card" style="margin-top:12px" id="lesson-code">
          <div class="between"><b>代码作业 · ${esc(d.lesson.sandbox.title)}</b>
            <span class="tiny muted">${esc(d.lesson.sandbox.lang)}</span></div>
          <p class="small muted" style="margin:6px 0 8px;white-space:pre-wrap">${esc(d.lesson.sandbox.desc)}</p>
          <textarea class="textarea" id="lesson-code-val" rows="12" style="min-height:260px;font-family:Consolas,Monaco,monospace;font-size:12.5px">${esc(d.lesson.sandbox.starter)}</textarea>
          <div class="row" style="gap:8px;margin-top:8px;align-items:center">
            <button class="btn sm" id="lesson-code-run">运行代码</button>
            <span class="tiny muted">Python 可在线运行；JS 请到「练习-编程练习」运行</span>
          </div>
          <pre id="lesson-code-out" class="tiny" style="display:none;margin-top:8px;background:#111;color:#0f0;padding:10px;border-radius:6px;max-height:180px;overflow:auto"></pre>
        </div>` : ""}
        ${quiz && quiz.questions.length ? `
        <div class="card" style="margin-top:12px" id="quiz-card">
          <div class="between"><b>随堂测验</b>
            <span class="tiny muted">${quiz.last ? "上次 " + quiz.last.score + "/" + quiz.last.total : "首次作答"}</span></div>
          <div id="quiz-body">
            ${quiz.questions.map((q, qi) => `
              <div class="quiz-q" data-q="${q.id}">
                <div class="stem">${qi + 1}. ${esc(q.stem)}</div>
                ${q.options.map((op, oi) => `
                  <label class="quiz-opt">
                    <input type="checkbox" value="${oi}" data-qid="${q.id}">
                    <span>${String.fromCharCode(65 + oi)}. ${esc(op)}</span>
                  </label>`).join("")}
              </div>`).join("")}
          </div>
          <div id="quiz-result"></div>
          <div class="row" style="justify-content:flex-end;margin-top:10px">
            <button class="btn solid" id="quiz-submit">提交测验</button>
          </div>
        </div>` : ""}
        <div class="card tight between" style="margin-top:12px">
          <button class="btn" id="prev" ${d.prev_id ? "" : "disabled"}>上一节</button>
          <div class="row">
            <span class="small muted">进度 ${d.progress}%</span>
            <button class="btn solid" id="done">${d.lesson.done ? "复习完成" : "标记完成"}</button>
            <button class="btn" id="next" ${d.next_id ? "" : "disabled"}>下一节</button>
          </div>
        </div>
      </div>
    </div>
  `);
  $$("[data-go]").forEach((el) => el.onclick = () => { location.hash = "#/lesson/" + el.dataset.go; });
  if (d.prev_id) $("#prev").onclick = () => { location.hash = "#/lesson/" + d.prev_id; };
  if (d.next_id) $("#next").onclick = () => { location.hash = "#/lesson/" + d.next_id; };
  const codeRun = $("#lesson-code-run");
  if (codeRun) codeRun.onclick = async () => {
    const out = $("#lesson-code-out");
    out.style.display = "block";
    out.textContent = "运行中…";
    try {
      const r = await api("/api/sandbox/run", { method: "POST", body: {
        task_id: d.lesson.sandbox.id, code: $("#lesson-code-val").value } });
      const lines = (r.results || []).map((x, i) =>
        `${x.ok ? "✅" : "❌"} 用例 ${i + 1}：${x.got ? "输出 " + x.got : "无输出"}${x.error ? "\n" + x.error : ""}`);
      out.textContent = `通过 ${r.passed}/${r.total}\n` + lines.join("\n");
    } catch (e) { out.textContent = e.message; }
  };
  const qs = $("#quiz-submit");
  if (qs) qs.onclick = async () => {
    const answers = {};
    $$("#quiz-body [data-q]").forEach((box) => {
      const qid = box.dataset.q;
      const picked = $$(`input[data-qid="${qid}"]:checked`).map((i) => +i.value);
      answers[qid] = picked;
    });
    try {
      const r = await api(`/api/lessons/${id}/quiz`, { method: "POST", body: { answers } });
      const wrong = r.details.filter((x) => !x.correct);
      $("#quiz-result").innerHTML = `
        <div class="quiz-result">
          <b style="font-size:22px">${r.score}/${r.total}</b>
          <span class="tag ${r.pct >= 60 ? "green" : "red"}">${r.pct} 分</span>
          <span class="tiny muted">${r.evidence_created.length ? "已生成测验证据：" + r.evidence_created.map((x) => x.code + " +" + x.weight).join("、") : ""}</span>
          ${r.points_gained ? `<span class="tag red">+${r.points_gained} 积分</span>` : ""}
          ${r.streak ? `<span class="tiny muted">🔥 连续 ${r.streak} 天</span>` : ""}
        </div>
        ${wrong.map((x) => `<div class="quiz-explain">第 ${r.details.indexOf(x) + 1} 题答错：${esc(x.explanation || "")}</div>`).join("")}
        ${r.badges_earned.length ? `<div class="tiny muted">达成岗位目标：${r.badges_earned.map((b) => esc(b.milestone)).join("、")}</div>` : ""}`;
      qs.textContent = "重新作答";
      qs.onclick = () => render();
    } catch (e) { toast(e.message, true); }
  };
  $("#done").onclick = async () => {
    const r = await api("/api/lessons/" + d.lesson.id + "/complete", { method: "POST" });
    let msg = "进度 " + r.progress + "%";
    if (r.points_gained) msg += ` · +${r.points_gained} 积分`;
    if (r.streak) msg += ` · 🔥 连续 ${r.streak} 天`;
    if (r.evidence_created.length) msg = "课程完成，获得能力证据：" + r.evidence_created.map((x) => x.code + " +" + x.weight).join("、");
    if (r.badges_earned.length) msg += "；达成岗位目标：" + r.badges_earned.map((b) => b.milestone).join("、");
    toast(msg);
    if (d.next_id) location.hash = "#/lesson/" + d.next_id; else render();
  };
}

function growthTabs(active) {
  return `<div class="growth-tabs">
    <a class="btn sm ${active === "abilities" ? "solid" : ""}" href="#/competencies">能力项</a>
    <a class="btn sm ${active === "milestones" ? "solid" : ""}" href="#/milestones">岗位方向</a>
  </div>`;
}

/* ---------------- 能力成长 ---------------- */
async function viewCompetencies() {
  const d = await api("/api/competencies");
  const filter = S.filter.domain;
  const disc = S.compDisc || "";
  let items = filter ? d.items.filter((i) => i.domain === filter) : d.items;
  if (disc) items = items.filter((i) => i.discipline === disc);
  const gq = (S.growthQ || "").trim().toLowerCase();
  if (gq) items = items.filter((i) => (i.title + " " + i.code + " " + (i.description || "") + " " + (i.domain || "") + " " + (i.discipline || "")).toLowerCase().includes(gq));
  const cards = items.map((i) => `
    <div class="comp" data-comp="${esc(i.code)}">
      <div class="between"><span class="small muted">${esc(i.discipline || "")}</span>
        <span class="level ${levelCls(i.score)}">${S.user ? levelText(i.score) : "登录查看"}</span></div>
      <h3>${esc(i.title)}</h3>
      <div class="score"><b>${S.user ? i.score : "—"}</b><span>/ 100 · ${esc(i.level)}</span></div>
      <div class="bar"><i style="width:${S.user ? i.score : 0}%"></i></div>
      <div class="between small muted" style="margin-top:8px">
        <span>${i.covered_by} 门课程覆盖</span>
        <span>${i.prereqs.length ? "前置 " + i.prereqs.length + " 项" : "无前置"}</span></div>
    </div>`).join("");
  layout("competencies", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>能力成长</h2>
      <p>${d.stats.total} 个能力项、${d.domains.length} 个方向；分数只来自证据，登录后可反查</p>
      ${S.user ? "" : `<div class="row" style="gap:8px;margin-top:8px">
        <button class="btn sm solid" id="cp-login">登录查看我的分数</button>
      </div>`}</div>
      <div class="col" style="align-items:flex-end">
        ${growthTabs("abilities")}
      </div></div>
    <div class="card tight" style="margin-bottom:16px">
      <div class="row" style="flex-wrap:wrap;gap:6px;margin-bottom:8px;align-items:center">
        <span class="small muted filter-label">学科</span>
        <button class="btn sm ${disc ? "" : "solid"}" data-cdisc="">全部</button>
        ${(d.disciplines || []).map((x) => `<button class="btn sm ${disc === x.code ? "solid" : ""}"
          data-cdisc="${esc(x.code)}">${esc(x.code)}</button>`).join("")}
        <div class="grow"></div>
        <input class="input" id="growth-q" value="${esc(S.growthQ || "")}" placeholder="搜索能力项 / 岗位方向" style="width:200px">
        <button class="btn sm" id="growth-q-go">搜索</button>
        ${S.growthQ ? '<button class="btn sm ghost" id="growth-q-clear">清空</button>' : ""}
      </div>
      <div class="row" style="flex-wrap:wrap;gap:6px;align-items:center">
        <span class="small muted filter-label">方向</span>
        <button class="btn sm ${filter ? "" : "solid"}" data-dom="">全部</button>
        ${d.domains.map((dm) => `<button class="btn sm ${filter === dm.code ? "solid" : ""}" data-dom="${esc(dm.code)}">${esc(dm.name)}</button>`).join("")}
      </div>
    </div>
    <div class="comp-grid">${cards}</div>
  `);
  $$("[data-cdisc]").forEach((b) => b.onclick = () => { S.compDisc = b.dataset.cdisc; render(); });
  const gqEl = $("#growth-q");
  if (gqEl) {
    const go = () => { S.growthQ = gqEl.value.trim(); render(); };
    gqEl.onkeydown = (e) => { if (e.key === "Enter") go(); };
    $("#growth-q-go").onclick = go;
    const gc = $("#growth-q-clear");
    if (gc) gc.onclick = () => { S.growthQ = ""; render(); };
  }
  const cl = $("#cp-login"); if (cl) cl.onclick = () => needLogin();
  $$("[data-dom]").forEach((b) => b.onclick = () => { S.filter.domain = b.dataset.dom; render(); });
  $$("[data-comp]").forEach((el) => el.onclick = () => competencyModal(el.dataset.comp));
}

async function viewMatrix() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后查看能力矩阵</h3>
      <button class="btn solid" id="tip-login">登录</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const d = await api("/api/workbench");
  layout("competencies", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>能力矩阵</h2>
      <p>每格 = 一项能力，颜色越深分数越高；虚线框 = 建议优先补</p></div>
      <div class="row" style="gap:8px">
        <a class="btn sm" href="#/workbench">← 个人中心</a>
        <a class="btn sm solid" href="#/competencies">能力成长</a>
      </div></div>
    <div class="card">${matrixHtml(d.radar)}</div>
  `);
}

async function competencyModal(code) {
  const d = await api("/api/competencies/" + encodeURIComponent(code));
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:6px">
        <div><span class="small muted">${esc(d.item.discipline || "")}</span>
          <h2 style="margin:2px 0 0;font-size:20px">${esc(d.item.title)}</h2></div>
        <div style="text-align:right"><b style="font-size:24px">${S.user ? d.item.score : "—"}</b>
          <div class="small muted">${S.user ? esc(d.item.level_of) : "登录后显示"}</div></div>
      </div>
      <p class="small" style="color:var(--ink-2);margin:8px 0 6px">${esc(d.item.description || "")}</p>
      <div class="row small muted" style="gap:14px;flex-wrap:wrap;margin-bottom:14px">
        <span>方向：${esc(d.item.domain)}</span><span>等级：${esc(d.item.level)}</span>
        ${d.prereqs.length ? `<span>前置：${d.prereqs.map(esc).join(" / ")}</span>` : ""}
      </div>
      <div class="between"><b>能提升它的课程</b><span class="small muted">完成即记入证据</span></div>
      <div style="margin:8px 0 14px">
        ${d.covered_by.map((c) => `
          <div class="between" style="padding:7px 0;border-bottom:1px solid #f2f2f2">
            <div><b class="small">${esc(c.emoji)} ${esc(c.title)}</b>
              <div class="tiny muted">贡献 ${c.weight} 分 · ${c.hours} 课时</div></div>
            <div class="row">${c.finished ? '<span class="tag green">已完成</span>' : ""}
              <button class="btn sm" data-go="${c.course_id}">课程</button></div>
          </div>`).join("") || '<div class="small muted">暂无课程覆盖</div>'}
      </div>
      ${S.user ? `
      <div class="between"><b>我的证据</b><span class="small muted">${d.evidences.length} 条</span></div>
      <div style="margin-top:6px">
        ${d.evidences.map((e) => `
          <div class="between small" style="padding:5px 0;border-bottom:1px solid #f2f2f2">
            <span>${esc(e.source)} <span class="muted">${esc(e.note || "")}</span></span>
            <span class="tag red">+${e.weight}</span></div>`).join("") || '<div class="small muted">暂无证据</div>'}
      </div>` : `<div class="login-tip" style="padding:16px"><p style="margin:0 0 10px">登录后可看到自己的证据与分数</p>
        <button class="btn sm solid" data-login>登录</button></div>`}
      <div class="between" style="margin-top:14px"><b>配套学习资源</b><span class="small muted">${d.resources.length} 条</span></div>
      <div style="margin-top:6px">
        ${d.resources.map((r) => `
          <div class="between small" style="padding:5px 0;border-bottom:1px solid #f2f2f2">
            <span><span class="tag">${esc(r.provider)}</span> ${esc(r.title)}</span>
            <a class="btn sm" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">打开</a>
          </div>`).join("")}
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:16px">
        <button class="btn ghost sm" data-close>关闭</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $("[data-close]", mask).onclick = close;
  $$("[data-go]", mask).forEach((b) => b.onclick = () => { close(); location.hash = "#/course/" + b.dataset.go; });
  const lg = $("[data-login]", mask); if (lg) lg.onclick = () => { close(); needLogin(); };
}

/* ---------------- 岗位方向 ---------------- */
async function viewMilestones() {
  const d = await api("/api/milestones");
  const gq = (S.growthQ || "").trim().toLowerCase();
  const msItems = gq ? d.items.filter((m) => (m.title + " " + (m.description || "") + " " + (m.cert_hint || "")).toLowerCase().includes(gq)) : d.items;
  const cards = msItems.map((m) => `
    <div class="ms ${m.achieved ? "got" : ""}">
      <div class="between">
        <div><span class="tag ${m.achieved ? "red" : "line"}">${m.achieved ? "已达成" : esc(m.level)}</span>
          <h3 style="margin:8px 0 2px">${esc(m.emoji)} ${esc(m.title)}</h3>
          <div class="tiny muted">${esc(m.cert_hint || "")}</div></div>
        <div style="text-align:right"><b style="font-size:20px">${S.user ? m.progress + "%" : "—"}</b>
          <div class="tiny muted">达成度</div></div>
      </div>
      <p class="small muted" style="margin:0">${esc(m.description || "")}</p>
      <div style="display:flex;flex-direction:column;gap:6px">
        ${m.requirements.map((r) => `
          <div class="req">
            <span>${esc(r.title)}</span>
            <span class="row" style="gap:6px;justify-content:flex-end">
              <span class="tiny muted">${S.user ? r.have + "/" + r.required : "要求 " + r.required}</span>
              <span class="tag ${r.met ? "red" : "line"}">${r.met ? "达标" : S.user ? "差 " + (r.required - r.have) : "—"}</span>
            </span>
          </div>`).join("")}
      </div>
      <div class="row" style="margin-top:auto">
        ${m.achieved ? `<span class="tag red">徽章 ${esc(m.badge ? m.badge.issued_at : "")}</span>`
          : `<button class="btn sm solid" data-ms="${m.id}">${S.user ? "按此目标规划路径" : "登录后生成路径"}</button>`}
      </div>
    </div>`).join("");
  layout("competencies", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>岗位方向</h2>
      <p>一组能力项达到阈值即达成，达成即发放可追溯徽章</p>
      <div class="row" style="gap:8px;margin-top:8px">
        ${S.user ? "" : `<button class="btn sm solid" id="ms-login">登录查看我的进度</button>`}
      </div></div>
      <div class="col" style="align-items:flex-end">
        ${growthTabs("milestones")}
      </div></div>
    <div class="card tight" style="margin-bottom:16px">
      <div class="row" style="gap:8px">
        <input class="input" id="growth-q" value="${esc(S.growthQ || "")}" placeholder="搜索能力项 / 岗位方向" style="width:240px">
        <button class="btn sm" id="growth-q-go">搜索</button>
        ${S.growthQ ? '<button class="btn sm ghost" id="growth-q-clear">清空</button>' : ""}
      </div>
    </div>
    <div class="grid g2">${cards}</div>
  `);
  const ml = $("#ms-login"); if (ml) ml.onclick = () => needLogin();
  const gqEl2 = $("#growth-q");
  if (gqEl2) {
    const go2 = () => { S.growthQ = gqEl2.value.trim(); render(); };
    gqEl2.onkeydown = (e) => { if (e.key === "Enter") go2(); };
    $("#growth-q-go").onclick = go2;
    const gc2 = $("#growth-q-clear");
    if (gc2) gc2.onclick = () => { S.growthQ = ""; render(); };
  }
  $$("[data-ms]").forEach((b) => b.onclick = () => {
    if (!S.user) { needLogin(); return; }
    S.pathTarget = { type: "milestone", id: +b.dataset.ms };
    location.hash = "#/path";
  });
}

/* ---------------- 岗位 ---------------- */
async function viewJobs(tab) {
  const isRecommend = tab === "recommend";
  const isApps = tab === "apps";
  const q = S.jobsQ || "";
  const city = S.jobsCity || "";
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (city) params.set("city", city);

  let d = null, career = null, apps = null;
  if (isApps) {
    apps = await api("/api/jobs/my/applications");
  } else if (isRecommend) {
    career = await api("/api/career/recommend");
  } else {
    d = await api("/api/jobs" + (params.toString() ? "?" + params : ""));
  }


  let body = "";
  if (isApps) {
    body = `<div class="card">${applicationsCard(apps)}</div>`;
  } else if (isRecommend) {
    body = `
      <div class="card" style="margin-bottom:14px;background:linear-gradient(135deg,#fff,#fff5f5)">
        <div class="between" style="flex-wrap:wrap;gap:10px">
          <div><b>你的优势方向</b>
            <div style="margin-top:6px">${career.strengths_direction.map((x) =>
              `<span class="tag red">${esc(x.discipline)} · 平均 ${x.avg} 分 · 覆盖 ${x.coverage}%</span>`).join(" ")}</div></div>
          <div class="small muted" style="max-width:560px">${esc(career.summary || "先完成一些课程和项目，推荐会更准。")}</div>
        </div>
      </div>
      <div class="grid" style="gap:12px">
        ${career.items.map((j) => `
          <div class="job" data-job="${j.job_id}">
            <div class="match-ring" style="--p:${j.match}"><span>${j.match}%</span></div>
            <div class="grow">
              <div class="between"><h3>${esc(j.title)}</h3><span class="salary">${j.salary_min}-${j.salary_max}K</span></div>
              <div class="small muted">${esc(j.company)} · ${esc(j.city)} · 满足 ${j.satisfied}/${j.required} 项</div>
              <div class="row" style="margin-top:6px;flex-wrap:wrap">
                ${j.gaps.slice(0, 3).map((g) => `<span class="tag line">还差 ${esc(g.title)} ${g.have}/${g.required}</span>`).join("")}
                ${j.courses[0] ? `<span class="tag red">先学《${esc(j.courses[0].title)}》约 ${j.hours}h</span>` : ""}
              </div>
            </div>
          </div>`).join("") || '<div class="empty">暂无推荐</div>'}
      </div>
      <p class="small muted" style="margin-top:14px">企业与岗位为教学示例，能力要求按真实招聘 JD 结构编写。</p>`;
  } else {
    const cards = d.items.map((j) => `
      <div class="job" data-job="${j.id}">
        <div class="match-ring" style="--p:${j.match}"><span>${j.match}%</span></div>
        <div class="grow">
          <div class="between"><h3>${esc(j.title)}</h3><span class="salary">${j.salary_min}-${j.salary_max}K</span></div>
          <div class="small muted">${esc(j.company)} · ${esc(j.city)} · ${esc(j.education)} · ${esc(j.experience)}</div>
          <div class="row" style="margin-top:6px;flex-wrap:wrap">
            ${j.tags.slice(0, 4).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}
            <span class="tag line">满足 ${j.satisfied}/${j.required} 项</span>
            ${S.user && j.applied ? '<span class="tag green">已投递</span>' : ""}
          </div>
          <div class="row" style="margin-top:8px">
            <button class="btn sm" data-hr="${j.hr_id || 0}">联系 HR</button>
          </div>
        </div>
      </div>`).join("");
    body = `
      <div class="card tight" style="margin-bottom:16px">
        <div class="row" style="gap:8px;flex-wrap:wrap">
          <input class="input" id="jb-q" value="${esc(q)}" placeholder="搜索岗位 / 公司 / 城市 / 技术要求" style="flex:1;min-width:220px">
          <button class="btn solid" id="jb-search">搜索</button>
          <button class="btn" id="jb-filter">筛选${city ? " · " + esc(city) : ""}</button>
          ${(q || city) ? '<button class="btn ghost" id="jb-clear">清空</button>' : ""}
          <span class="tiny muted" style="align-self:center">共 ${d.stats.total} 个岗位 · ${d.cities.length} 个城市</span>
        </div>
        ${(q || city) ? `<div class="tiny muted" style="margin-top:6px">当前筛选：${q ? "关键词「" + esc(q) + "」" : ""}${q && city ? " · " : ""}${city ? "城市「" + esc(city) + "」" : ""}</div>` : ""}
      </div>
      <div class="grid" style="gap:12px">${cards || '<div class="empty">没有匹配岗位，换个关键词或城市试试</div>'}</div>
      <p class="small muted" style="margin-top:14px">企业与岗位为教学示例，能力要求按真实招聘 JD 结构编写。</p>`;
  }

  layout("jobs", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>求职</h2>
      <p>岗位广场、按能力推荐、投递记录都在这里</p></div>
      <div class="col" style="align-items:flex-end">${jobTabs(isApps ? "apps" : isRecommend ? "recommend" : "plaza")}</div>
    </div>
    ${body}
  `);

  if (!isRecommend && !isApps) {
    const jl = $("#jb-login"); if (jl) jl.onclick = () => needLogin();
    const doSearch = () => { S.jobsQ = $("#jb-q").value.trim(); render(); };
    $("#jb-search").onclick = doSearch;
    $("#jb-q").onkeydown = (e) => { if (e.key === "Enter") doSearch(); };
    const clear = $("#jb-clear");
    if (clear) clear.onclick = () => { S.jobsQ = ""; S.jobsCity = ""; render(); };
    $("#jb-filter").onclick = () => jobFilterModal(d.cities);
  }
  $$("[data-job]").forEach((el) => el.onclick = () => jobModal(+el.dataset.job));
}

function jobFilterModal(cities) {
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:17px">筛选岗位</b>
        <button class="btn sm ghost" data-close>取消</button>
      </div>
      <input class="input" id="jf-city-q" placeholder="搜索城市，如：深圳 / 杭州" style="width:100%">
      <div class="tiny muted" style="margin:10px 0 6px">城市（单选）</div>
      <div class="jf-chips" id="jf-chips"></div>
      <div class="row" style="justify-content:space-between;margin-top:14px">
        <button class="btn ghost" id="jf-reset">重置</button>
        <button class="btn solid" id="jf-apply">应用筛选</button>
      </div>
      <div class="tiny muted" style="margin-top:8px">提示：关键词搜索也支持城市，比如直接搜“上海”。</div>
    </div>`;
  document.body.appendChild(mask);
  let sel = S.jobsCity || "";
  const draw = () => {
    const kw = $("#jf-city-q", mask).value.trim();
    const list = ["", ...cities.filter((c) => !kw || c.includes(kw))];
    $("#jf-chips", mask).innerHTML = list.map((c) =>
      `<span class="chk ${sel === c ? "on" : ""}" data-city-pick="${esc(c)}">${c || "全部城市"}</span>`).join("")
      || '<span class="tiny muted">没有匹配的城市</span>';
    $$("[data-city-pick]", mask).forEach((el) => el.onclick = () => { sel = el.dataset.cityPick; draw(); });
  };
  draw();
  $("#jf-city-q", mask).oninput = draw;
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $$("[data-close]", mask).forEach((b) => b.onclick = close);
  $("#jf-reset", mask).onclick = () => { sel = ""; draw(); };
  $("#jf-apply", mask).onclick = () => { S.jobsCity = sel; close(); render(); };
}

async function jobModal(id) {
  const j = await api("/api/jobs/" + id);
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between">
        <div><h2 style="margin:0;font-size:20px">${esc(j.title)}</h2>
          <div class="small muted" style="margin-top:4px">${esc(j.company)} · ${esc(j.city)} · ${j.salary_min}-${j.salary_max}K</div></div>
        <div class="match-ring" style="--p:${j.match}"><span>${j.match}%</span></div>
      </div>
      <div class="row small" style="margin:10px 0;flex-wrap:wrap">
        ${j.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}
      </div>
      <p class="small" style="color:var(--ink-2)">${esc(j.description || "")}</p>
      <div class="between" style="margin-top:12px"><b class="small">能力要求${S.user ? "与我的情况" : ""}</b>
        <span class="tiny muted">${S.user ? "满足 " + j.match_detail.satisfied + "/" + j.required + " 项" : "要求 " + j.required + " 项"}</span></div>
      <div style="margin-top:6px">
        ${j.requirements.map((r) => `
          <div style="padding:8px 0;border-bottom:1px solid #f2f2f2">
            <div class="between">
              <span class="small">${esc(r.title)}</span>
              <span class="row" style="gap:8px">
                <span class="tiny muted">${S.user ? r.have + "/" + r.required : "要求 " + r.required}</span>
                <span class="tag ${r.status === "已具备" ? "green" : "line"}">${S.user ? esc(r.status) : "—"}</span>
              </span>
            </div>
            <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px">
              <span class="tiny muted" style="width:30px">课程</span>
              ${r.courses.length ? r.courses.map((c) => `
                <button class="btn sm" data-req-course="${c.id}">${esc(c.title)}</button>`).join("")
                : '<span class="tiny muted">暂无课程覆盖</span>'}
            </div>
            <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:4px">
              <span class="tiny muted" style="width:30px">资料</span>
              ${r.resources.length ? r.resources.map((x) => `
                <a class="tag" href="${esc(x.url)}" target="_blank" rel="noopener noreferrer"
                   title="${esc(x.title)}">${esc(x.provider)} · ${esc(x.title)}</a>`).join("")
                : '<span class="tiny muted">暂无资源</span>'}
            </div>
          </div>`).join("")}
      </div>
      ${j.gap_courses.length ? `
        <div class="between" style="margin-top:12px"><b class="small">补差距的课程</b></div>
        <div>${j.gap_courses.map((g) => `
          <div class="between" style="padding:6px 0">
            <span class="small">${esc(g.title)}</span>
            <button class="btn sm" data-gap="${g.course_id}">去看</button></div>`).join("")}</div>` : ""}
      <div class="between" style="margin-top:16px">
        <button class="btn ghost sm" data-close>关闭</button>
        <div class="row">
          <button class="btn sm" id="j-hr">联系企业 HR</button>
          ${!S.user ? `<button class="btn sm solid" data-login>登录后投递</button>`
            : j.application ? `<span class="tag red">投递状态：${esc(j.application.status)}</span>`
              : `<button class="btn sm solid" id="j-apply">投递（匹配 ${j.match}%）</button>
                 <button class="btn sm" id="j-path">生成达标路径</button>`}
        </div>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $("[data-close]", mask).onclick = close;
  const lg = $("[data-login]", mask); if (lg) lg.onclick = () => { close(); needLogin(); };
  $$("[data-gap]", mask).forEach((b) => b.onclick = () => { close(); location.hash = "#/course/" + b.dataset.gap; });
  $$("[data-req-course]", mask).forEach((b) => b.onclick = () => { close(); location.hash = "#/course/" + b.dataset.reqCourse; });
  const pa = $("#j-path", mask);
  if (pa) pa.onclick = async () => {
    await api("/api/path", { method: "POST", body: { target_type: "job", target_id: id, weekly_hours: 6 } });
    close(); toast("已生成达标路径"); location.hash = "#/path"; setTimeout(render, 50);
  };
  const hrBtn = $("#j-hr", mask);
  if (hrBtn) hrBtn.onclick = () => {
    if (!S.user) { close(); needLogin(); return; }
    close();
    if (j.hr_id) messagesModal(j.hr_id);
    else toast("该岗位暂未关联企业联系人", true);
  };
  const ap = $("#j-apply", mask);
  if (ap) ap.onclick = async () => {
    try {
      const r = await api("/api/jobs/" + id + "/apply", { method: "POST", body: { note: "" } });
      toast("投递成功，匹配快照 " + r.match_snapshot); close(); render();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------------- 学习资源 ---------------- */
async function viewResources() {
  const f = S.resFilter;
  const params = new URLSearchParams();
  if (f.kind) params.set("kind", f.kind);
  if (f.provider) params.set("provider", f.provider);
  if (f.q) params.set("q", f.q);
  const d = await api("/api/resources" + (params.toString() ? "?" + params : ""));
  const q = (f.q || "").trim();
  const hl = (text) => {
    const raw = esc(text || "");
    if (!q) return raw;
    const safe = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    try { return raw.replace(new RegExp("(" + safe + ")", "ig"), "<mark>$1</mark>"); }
    catch (e) { return raw; }
  };
  const cards = d.items.map((r) => `
    <div class="card tight" style="display:flex;flex-direction:column;gap:8px">
      <div class="between"><span class="tag red">${esc(r.provider)}</span>
        <span class="tiny muted">${esc(r.kind_label)} · ${esc(r.level)}</span></div>
      <b style="font-size:14.5px;line-height:1.45">${hl(r.title)}</b>
      <div class="tiny muted">${hl(r.note || "")}</div>
      <div class="between" style="margin-top:auto">
        <span class="tiny muted">${hl(r.competency ? r.competency.title : "")}</span>
        <a class="btn sm" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">打开</a>
      </div>
    </div>`).join("");
  layout("resources", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>学习资源</h2>
      <p>${d.total} 条资源，按能力项挂载：语法速查、官方文档、开源仓库、体系课程</p></div>
      <div class="col" style="align-items:flex-end">${resTabs("resources")}</div></div>
    <div class="card tight" style="margin-bottom:16px">
      <div class="row" style="gap:8px;flex-wrap:wrap;margin-bottom:10px">
        <input class="input" id="r-q" value="${esc(q)}" placeholder="搜索资源标题 / 来源 / 说明 / 能力项" style="flex:1;min-width:220px">
        <button class="btn solid" id="r-search">搜索</button>
        ${(q || f.kind || f.provider) ? '<button class="btn ghost" id="r-clear">清空筛选</button>' : ""}
        <span class="tiny muted" style="align-self:center">共 ${d.total} 条${q ? " · 搜索「" + esc(q) + "」" : ""}</span>
      </div>
      <div class="row" style="flex-wrap:wrap;gap:6px">
        <span class="small muted">类型</span>
        <button class="btn sm ${!f.kind ? "solid" : ""}" data-kind="">全部</button>
        ${d.kinds.map((k) => `<button class="btn sm ${f.kind === k.code ? "solid" : ""}" data-kind="${esc(k.code)}">${esc(k.label)} ${k.count}</button>`).join("")}
        <div class="grow"></div>
        <select class="select" id="r-provider" style="width:170px">
          <option value="">全部来源</option>
          ${d.providers.map((p) => `<option ${f.provider === p.name ? "selected" : ""}>${esc(p.name)}（${p.count}）</option>`).join("")}
        </select>
      </div>
    </div>
    <div class="grid g3">${cards || '<div class="empty">没有匹配资源，换个关键词试试</div>'}</div>
    <p class="small muted" style="margin-top:16px">外部资源仅作学习参考，版本与内容以来源网站为准；社区内容请注意甄别时效性。</p>
  `);
  $$("[data-kind]").forEach((b) => b.onclick = () => { S.resFilter.kind = b.dataset.kind; render(); });
  $("#r-provider").onchange = (e) => { S.resFilter.provider = e.target.value; render(); };
  const doSearch = () => { S.resFilter.q = $("#r-q").value.trim(); render(); };
  $("#r-search").onclick = doSearch;
  $("#r-q").onkeydown = (e) => { if (e.key === "Enter") doSearch(); };
  const clr = $("#r-clear");
  if (clr) clr.onclick = () => { S.resFilter = { kind: "", provider: "", q: "" }; render(); };
}

/* ---------------- 工作台（需登录） ---------------- */
async function viewWorkbench() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后查看你的能力档案</h3>
      <p>工作台会显示能力雷达、最近的岗位方向、岗位匹配和下一步建议</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const [d, certs, exp, comps] = await Promise.all([
    api("/api/workbench"), api("/api/certificates/mine"),
    api("/api/profile/export"), api("/api/competencies"),
  ]);
  const st = d.stats;
  const nm = d.nearest_milestone;
  layout("", `
    <div class="between" style="margin-bottom:18px">
      <div><h2 style="margin:0;font-size:22px">个人中心</h2>
        <p class="muted small" style="margin:4px 0 0">${esc(S.user.name)} · ${esc(S.user.school || "")} ${esc(S.user.major || "")} · 平均 ${st.avg_score} 分</p></div>
      <div class="row" style="gap:8px;flex-wrap:wrap">
        <a class="btn" href="#/goals">学习目标</a>
        <a class="btn" href="#/chain">知识链</a>
        <a class="btn solid" href="#/path">规划路径</a>
      </div>
    </div>
    <div class="grid g4">
      <div class="stat"><b>${st.avg_score}</b><span>能力平均分</span></div>
      <div class="stat"><b>${st.strong}</b><span>熟练及以上</span></div>
      <div class="stat"><b>${st.finished_courses}</b><span>已完成课程</span></div>
      <div class="stat"><b>${st.badges}</b><span>成就徽章</span></div>
    </div>

    <div class="grid" style="grid-template-columns:1fr 1fr;margin-top:18px">
      <div class="card">
        <div class="between"><b>T 型画像</b>
          <span class="tag red">${esc(S.user.primary_discipline || "未设主学科")}${(d.user.secondary || []).length ? " + " + d.user.secondary.map(esc).join(" / ") : ""}</span></div>
        <div class="tcard" style="margin-top:12px">
          <div class="tring" style="--p:${(d.disciplines.find((x) => x.discipline === S.user.primary_discipline) || {}).avg || 0}">
            <div class="v"><b>${(d.disciplines.find((x) => x.discipline === S.user.primary_discipline) || {}).avg || 0}</b><span>主学科深度</span></div>
          </div>
          <div>
            ${d.disciplines.map((x) => `
              <div class="disc-row ${x.discipline === S.user.primary_discipline ? "main" : "second"}">
                <span>${esc(x.discipline)}</span>
                <div class="b"><i style="width:${x.avg}%"></i></div>
                <b>${x.avg}</b>
              </div>`).join("")}
            <div class="tiny muted" style="margin-top:6px">深色=主学科；辅学科看覆盖率，可在「学习目标」里改方向</div>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="between"><b>本周任务</b>
          <span class="tag ${d.tasks.some((t) => t.overdue) ? "red" : "line"}">待办 ${d.tasks_pending}${d.tasks.some((t) => t.overdue) ? " · 有逾期" : ""}</span></div>
        <div style="margin-top:8px">
          ${d.tasks.map((t) => `
            <div class="between small" style="padding:7px 0;border-bottom:1px solid #f2f2f2">
              <span>${t.overdue ? '<span class="tag red">逾期</span> ' : ""}${esc(t.title)}
                <span class="tiny muted">· 截止 ${esc(t.due_date || "-")}</span></span>
            </div>`).join("") || '<div class="small muted">暂无待办，去「我的路径」生成计划</div>'}
        </div>
        <div class="row" style="margin-top:10px;flex-wrap:wrap">
          <button class="btn sm" data-ct-evidence>提交证书 / 作品${d.certificates_pending ? `（${d.certificates_pending} 待审）` : ""}</button>
          <a class="btn sm" href="#/path">生成/更新路径</a>
        </div>
      </div>
    </div>

    <div class="grid" style="grid-template-columns:400px 1fr;margin-top:18px">
      <div class="card">
        <div class="between"><b>能力雷达</b><span class="tag line">满分 100</span></div>
        ${radarSvg(d.radar)}
        <div class="grid g2" style="gap:4px 12px">
          ${[...new Set(d.radar.map((i) => i.domain))].map((dom) => {
            const g = d.radar.filter((i) => i.domain === dom);
            const v = Math.round(g.reduce((s, i) => s + i.score, 0) / g.length);
            return `<div class="between small"><span class="muted">${esc(dom)}</span><b>${v}</b></div>`;
          }).join("")}
        </div>
      </div>
      <div>
        ${nm ? `<div class="card tight" style="margin-bottom:14px">
          <div class="between"><div><span class="tag red">最近的岗位方向</span>
            <h3 style="margin:6px 0 2px;font-size:16px">${esc(nm.emoji)} ${esc(nm.title)}</h3>
            <div class="small muted">${esc(nm.description || "")}</div></div>
            <b style="font-size:22px">${nm.progress}%</b></div>
          <div class="bar" style="margin-top:10px"><i style="width:${nm.progress}%"></i></div>
          <div class="row" style="margin-top:8px;flex-wrap:wrap">
            ${nm.requirements.map((r) => `<span class="tag ${r.met ? "red" : "line"}">${esc(r.title || r.code)} ${r.have}/${r.required}</span>`).join("")}
          </div></div>` : ""}
        <div class="card tight">
          <div class="between"><b>岗位匹配</b><a class="small" href="#/jobs">全部 →</a></div>
          ${d.jobs.map((j) => `
            <div class="between" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div><b class="small">${esc(j.title)}</b>
                <div class="tiny muted">${esc(j.company)} · ${esc(j.city)}</div></div>
              <span class="tag ${j.match >= 70 ? "red" : "line"}">${j.match}%</span>
            </div>`).join("")}
        </div>
      </div>
    </div>
    <div class="section">
      <div class="section-head"><div><h2>能力矩阵</h2>
        <p>每格 = 一项能力，颜色越深分数越高；虚线框 = 建议优先补</p></div></div>
      <div class="card">${matrixHtml(d.radar)}</div>
    </div>

    <div class="section">
      <div class="section-head"><div><h2>下一步建议</h2><p>按可提升的能力缺口排序</p></div></div>
      <div class="next-list">
        ${d.next_actions.map((a) => `
          <div class="next-row">
            <span class="next-title">${esc(a.emoji)} ${esc(a.title)}</span>
            <span class="tiny muted next-reason">${esc(a.reason || "")}</span>
            <span class="tag line">${a.hours}h</span>
            <button class="btn sm" data-course="${a.course_id}">查看课程</button>
          </div>`).join("") || '<div class="empty">已完成全部课程？去资源页扩展</div>'}
      </div>
    </div>
    <div class="section">
      <div class="section-head"><div><h2>证书 / 作品</h2>
        <p>证书、作品、报告都可以作为能力证明，教师审核后计入能力分</p></div>
        <button class="btn sm solid" id="ct-evidence">＋ 提交证书 / 作品</button></div>
      <div class="grid g2">
        <div class="card">
          <b>我的证书 / 作品</b>
          <div style="margin-top:10px">
            ${certs.items.map((c) => `
              <div style="padding:10px 0;border-bottom:1px solid #f2f2f2">
                <div class="between">
                  <div><b class="small">${esc(c.title)}</b>
                    <div class="tiny muted">${esc(c.competency ? c.competency.code + " · " + c.competency.title : "")}
                      ｜ ${esc(c.kind_label)} ｜ +${c.weight} 分</div></div>
                  <div>${c.status === "approved" ? '<span class="tag green">已通过</span>'
                    : c.status === "rejected" ? '<span class="tag line">未通过</span>'
                      : '<span class="tag" style="background:#fff4e5;color:#b45309">待审核</span>'}</div>
                </div>
                ${c.url ? `<a class="tiny" href="${esc(c.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--red)">查看链接</a>` : ""}
                ${c.reviewer_note ? `<div class="tiny muted">审核意见：${esc(c.reviewer_note)}</div>` : ""}
              </div>`).join("") || '<div class="empty">还没有提交过证书 / 作品</div>'}
          </div>
        </div>
        <div class="card">
          <div class="between"><b>我的证书 / 作品</b><span class="tiny muted">${exp.evidences.length} 条</span></div>
          <div style="margin-top:8px">
            ${exp.evidences.map((e) => `
              <div class="between small" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
                <span>${esc(e.competency)} <span class="muted">· ${esc(e.source)}</span></span>
                <span class="tag red">+${e.weight}</span>
              </div>`).join("") || '<div class="empty">暂无记录</div>'}
          </div>
        </div>
      </div>
    </div>
  `);
  const ev = () => evidenceModal(comps);
  const eb = $("#ct-evidence"); if (eb) eb.onclick = ev;
  $$("[data-ct-evidence]").forEach((b) => b.onclick = ev);
  $$("[data-course]").forEach((b) => b.onclick = () => { location.hash = "#/course/" + b.dataset.course; });
  $$("[data-go-evidence]").forEach((b) => b.onclick = () => { location.hash = "#/evidence"; });
}

/* ---------------- 路径（需登录） ---------------- */
async function viewPath() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后生成学习路径</h3>
      <p>输入目标岗位或岗位方向，系统按能力缺口排课、排周次</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const [jobs, ms, latest, opts] = await Promise.all([
    api("/api/jobs"), api("/api/milestones"), api("/api/path/latest"), api("/api/profile/options"),
  ]);
  const plan = latest.plan;
  const cur = S.pathTarget || { type: "job", id: jobs.items[0] ? jobs.items[0].id : 1 };
  const mode = S.pathMode || (plan && plan.summary && plan.summary.mode === "combo" ? "combo" : "single");
  S.pathMode = mode;
  const targetLabels = [
    ...jobs.items.map((j) => ({ value: `job:${j.id}`, label: `岗位 · ${j.title}` })),
    ...ms.items.map((m) => ({ value: `milestone:${m.id}`, label: `岗位方向 · ${m.title}` })),
  ];
  const targetMap = {};
  targetLabels.forEach((t) => { targetMap[t.label] = t.value; });
  const curLabel = (targetLabels.find((t) => t.value === `${cur.type}:${cur.id}`) || targetLabels[0] || {}).label || "";
  const options = targetLabels.map((t) => `<option value="${esc(t.label)}"></option>`).join("");
  layout("", `
    <div class="section-head" style="margin-top:0"><div><h2>我的学习路径</h2>
      <p>目标 + 每周投入 → 缺口 → 选课 → 周次</p></div></div>
    <div class="card" style="margin-bottom:16px">
      <div class="row" style="margin-bottom:12px">
        <button class="btn sm ${mode === "single" ? "solid" : ""}" data-mode="single">单目标（岗位/方向）</button>
        <button class="btn sm ${mode === "combo" ? "solid" : ""}" data-mode="combo">组合路径（主学科 + 辅学科）</button>
      </div>
      <div class="grid g3" style="align-items:end;${mode === "combo" ? "display:none" : ""}" id="single-box">
        <div class="field"><label>目标（可直接输入关键字筛选）</label>
          <input class="input" id="p-target" list="p-target-list" value="${esc(curLabel)}"
                 placeholder="输入岗位或岗位方向，如：迁移 / 数据库 / 高可用">
          <datalist id="p-target-list">${options}</datalist>
        </div>
        <div class="field"><label>每周投入（小时）</label><input class="input" id="p-hours" type="number" value="6" min="2" max="40"></div>
        <div><button class="btn solid" id="p-gen" style="width:100%">生成路径</button></div>
      </div>
      <div style="${mode === "combo" ? "" : "display:none"}" id="combo-box">
        <div class="grid g3" style="align-items:end">
          <div class="field"><label>主学科（求深度）</label>
            <select class="select" id="p-primary">
              ${opts.disciplines.map((x) => `<option value="${esc(x.code)}" ${(S.user.primary_discipline || "软件") === x.code ? "selected" : ""}>${esc(x.name)}</option>`).join("")}
            </select></div>
          <div class="field"><label>每周投入（小时）</label><input class="input" id="p-hours2" type="number" value="6" min="2" max="40"></div>
          <div class="field"><label>深度权重：<b id="dw-label">70</b>%</label>
            <input type="range" id="p-depth" min="30" max="90" value="70" style="width:100%"></div>
        </div>
        <div style="margin-top:10px"><span class="small muted">辅学科（求广度，可多选）</span><br>
          ${opts.disciplines.map((x) => `<span class="chk" data-sec="${esc(x.code)}">${esc(x.name)}</span>`).join("")}
        </div>
        <div class="row" style="justify-content:flex-end;margin-top:10px">
          <button class="btn solid" id="p-gen2">生成组合路径</button>
        </div>
      </div>
    </div>
    <div id="plan-area">${plan ? planHtml(plan) : '<div class="empty"><span class="ico">→</span>还没有路径，先选目标生成一条</div>'}</div>
  `);
  $$("[data-mode]").forEach((b) => b.onclick = () => { S.pathMode = b.dataset.mode; render(); });
  const depth = $("#p-depth");
  if (depth) depth.oninput = () => { $("#dw-label").textContent = depth.value; };
  const secSet = new Set((S.user.secondary || []).filter(Boolean));
  S.pathSecondary = S.pathSecondary || secSet;
  $$("[data-sec]").forEach((b) => {
    if (S.pathSecondary.has(b.dataset.sec)) b.classList.add("on");
    b.onclick = () => {
      const code = b.dataset.sec;
      const primary = $("#p-primary").value;
      if (code === primary) { toast("主学科不能同时作为辅学科", true); return; }
      if (S.pathSecondary.has(code)) S.pathSecondary.delete(code); else S.pathSecondary.add(code);
      b.classList.toggle("on", S.pathSecondary.has(code));
    };
  });
  $("#p-gen").onclick = async () => {
    const typed = $("#p-target").value.trim();
    let val = targetMap[typed];
    if (!val) {
      const key = Object.keys(targetMap).find((k) => k.includes(typed));
      if (key) val = targetMap[key];
    }
    if (!val) { toast("没找到这个目标，请从输入框的建议里选一个", true); return; }
    const [type, id] = val.split(":");
    try {
      await api("/api/path", { method: "POST", body: {
        target_type: type, target_id: +id, weekly_hours: +$("#p-hours").value || 6 } });
      toast("路径已生成，并已拆成本周任务");
      render();
    } catch (e) { toast(e.message, true); }
  };
  $("#p-gen2").onclick = async () => {
    try {
      await api("/api/path", { method: "POST", body: {
        target_type: "combo", primary: $("#p-primary").value,
        secondary: [...S.pathSecondary], depth_weight: +$("#p-depth").value || 70,
        weekly_hours: +$("#p-hours2").value || 6 } });
      toast("组合路径已生成，并已拆成本周任务");
      render();
    } catch (e) { toast(e.message, true); }
  };
  $$("[data-plan-course]").forEach((b) => b.onclick = () => { location.hash = "#/course/" + b.dataset.planCourse; });
}

function planHtml(plan) {
  const s = plan.summary || {};
  if (!s.gaps) return '<div class="empty">该计划暂不可展示，请重新生成</div>';
  return `
    <div class="grid g4" style="margin-bottom:16px">
      <div class="stat"><b>${s.total_weeks}</b><span>预计周数</span></div>
      <div class="stat"><b>${s.steps_count}</b><span>需要学习的课程</span></div>
      <div class="stat"><b>${s.total_hours}</b><span>课时合计</span></div>
      <div class="stat"><b>${s.reachable ? "可达成" : "有缺口"}</b><span>达成判断</span></div>
    </div>
    <div class="card" style="margin-bottom:16px">
      <div class="between"><b>能力缺口</b>
        <span class="small muted">${esc(s.target_title)} · 每周 ${s.weekly_hours} 小时${s.mode === "combo" ? " · 深度权重 " + s.depth_weight + "%" : ""}</span></div>
      <div class="grid g2" style="margin-top:12px">
        ${s.gaps.map((g) => `
          <div style="border:1px solid var(--line);border-radius:4px;padding:10px 12px">
            <div class="between small"><b>${esc(g.title || g.code)}</b>
              <span class="tag ${g.met ? "red" : "line"}">${g.met ? "可补齐" : "仍有缺口"}</span></div>
            <div class="tiny muted" style="margin:2px 0 6px">${esc(g.title)}</div>
            <div class="bar"><i style="width:${Math.min(100, g.have)}%"></i></div>
            <div class="between tiny muted" style="margin-top:4px"><span>当前 ${g.have}</span><span>要求 ${g.required}</span><span>学完约 ${g.after}</span></div>
          </div>`).join("")}
      </div>
    </div>
    <div class="card">
      <div class="between"><b>路径时间轴</b><span class="small muted">${esc(s.note || "")}</span></div>
      <div class="timeline" style="margin-top:14px">
        ${plan.steps.map((st) => `
          <div class="tl-item ${st.step_type === "milestone" ? "done" : ""}">
            <div class="tl-card">
              <div class="between"><span class="tl-title">${esc(st.step_type === "milestone" ? "岗位目标检查点" : "课程 #" + st.ref_id)}</span>
                ${st.step_type === "course" ? `<span class="week-chip">第 ${st.start_week}-${st.end_week} 周 · ${st.weeks} 周</span>` : '<span class="tag red">检查点</span>'}</div>
              <div class="tl-meta">${esc(st.reason || "")}</div>
              ${st.step_type === "course" ? `<button class="btn sm" style="margin-top:8px" data-plan-course="${st.ref_id}">课程详情</button>` : ""}
            </div>
          </div>`).join("")}
      </div>
    </div>`;
}

/* ---------------- 知识圈（社区） ---------------- */
async function viewCommunity() {
  if (!S.user) {
    layout("resources", `<div class="login-tip"><h3>登录后加入知识圈</h3>
      <p>可以自己建话题、发帖、评论；不登录只能看公开内容</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const q = S.communityQ || "";
  const [d, comps] = await Promise.all([
    api("/api/community/topics" + (q ? "?q=" + encodeURIComponent(q) : "")),
    api("/api/competencies"),
  ]);
  const cards = d.items.map((t) => `
    <div class="topic" data-topic="${t.id}">
      <div class="head"><span class="em">${esc(t.emoji)}</span>
        <div><h3>${esc(t.title)}</h3>
          <div class="tiny muted">圈主 ${esc(t.owner)}${t.competency ? " ｜ " + esc(t.competency.title) : ""}</div></div>
        <div class="grow"></div>
        <button class="btn sm ${t.joined ? "ghost" : ""}" data-join="${t.id}">${t.joined ? "已加入" : "加入"}</button>
      </div>
      <div class="desc">${linkify(t.description || "")}</div>
      <div class="foot"><span>${t.members} 成员 · ${t.posts} 帖</span>
        <span>${t.tags.slice(0, 3).map((x) => "#" + esc(x)).join(" ")}</span></div>
    </div>`).join("");
  layout("resources", `
    <div class="section-head" style="margin-top:0"><div><h2>知识圈</h2>
      <p>任何人都可以创建话题；加入后发帖、评论，帖子可关联能力项</p></div>
      <div class="row" style="gap:10px;align-items:center">
        <button class="btn solid" id="tp-open">+ 创建话题</button>
      </div>
    </div>
    <div class="card tight" style="margin-bottom:16px">
      <div class="row" style="gap:8px">
        <input class="input" id="tp-search" value="${esc(q)}" placeholder="搜索话题、标签或帖子内容" style="flex:1">
        <button class="btn" id="tp-do-search">搜索</button>
        ${q ? '<button class="btn ghost" id="tp-clear">清空</button>' : ""}
      </div>
      ${q ? `<div class="tiny muted" style="margin-top:6px">搜索「${esc(q)}」的结果：${d.total} 个话题</div>` : ""}
    </div>
    <div class="topic-grid">${cards || '<div class="empty">没有找到相关话题</div>'}</div>
  `);

  $$("[data-topic]").forEach((el) => el.onclick = (e) => {
    if (e.target.closest("[data-join]")) return;
    location.hash = "#/topic/" + el.dataset.topic;
  });
  $$("[data-join]").forEach((b) => b.onclick = async (e) => {
    e.stopPropagation();
    try {
      const r = await api(`/api/community/topics/${b.dataset.join}/join`, { method: "POST" });
      toast(r.joined ? "已加入" : "已退出"); render();
    } catch (err) { toast(err.message, true); }
  });
  const doSearch = () => { S.communityQ = $("#tp-search").value.trim(); render(); };
  $("#tp-do-search").onclick = doSearch;
  $("#tp-search").onkeydown = (e) => { if (e.key === "Enter") doSearch(); };
  const clear = $("#tp-clear");
  if (clear) clear.onclick = () => { S.communityQ = ""; render(); };
  $("#tp-open").onclick = () => communityCreateModal(comps);
}

function communityCreateModal(comps) {
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:18px">创建话题</b>
        <button class="btn sm ghost" data-close>取消</button>
      </div>
      <div class="row" style="gap:8px">
        <input class="input" id="tp-emoji" value="💡" style="width:70px;text-align:center">
        <input class="input" id="tp-title" placeholder="话题标题，如：鸿蒙上架踩坑" style="flex:1">
      </div>
      <div style="display:flex;flex-direction:column;gap:8px;margin-top:8px">
        <textarea class="textarea" id="tp-desc" rows="2" placeholder="一句话介绍（可贴资源链接，自动变可点）"></textarea>
        <select class="select" id="tp-comp">
          <option value="">关联能力项（可选）</option>
          ${comps.items.map((i) => `<option value="${esc(i.code)}">${esc(i.title)}</option>`).join("")}
        </select>
        <input class="input" id="tp-tags" placeholder="标签，逗号分隔（可选）">
        <button class="btn solid" id="tp-create">创建话题</button>
        <div class="tiny muted">创建后你自动成为圈主，可邀请同学加入。</div>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $$("[data-close]", mask).forEach((b) => b.onclick = close);
  $("#tp-create", mask).onclick = async () => {
    try {
      const r = await api("/api/community/topics", { method: "POST", body: {
        title: $("#tp-title", mask).value.trim(),
        description: $("#tp-desc", mask).value.trim(),
        emoji: $("#tp-emoji", mask).value.trim() || "💡",
        competency_code: $("#tp-comp", mask).value,
        tags: $("#tp-tags", mask).value.trim() } });
      toast("话题已创建"); close(); location.hash = "#/topic/" + r.id;
    } catch (e) { toast(e.message, true); }
  };
}

async function viewTopic(id) {
  if (!S.user) { needLogin(); return; }
  const d = await api("/api/community/topics/" + id);
  const t = d.topic;
  const comps = await api("/api/competencies");
  layout("resources", `
    <div class="small muted" style="margin-bottom:10px"><a href="#/community">知识圈</a> / 话题</div>
    <div class="card" style="margin-bottom:16px">
      <div class="between">
        <div class="row" style="gap:10px">
          <span style="font-size:28px">${esc(t.emoji)}</span>
          <div><h2 style="margin:0;font-size:20px">${esc(t.title)}</h2>
            <div class="tiny muted">圈主 ${esc(t.owner)} · ${t.members} 成员 · ${t.posts} 帖
              ${t.competency ? " ｜ 关联 " + esc(t.competency.code) : ""}</div></div>
        </div>
        <button class="btn ${t.joined ? "ghost" : "solid"}" id="tp-join">${t.joined ? "已加入" : "加入话题"}</button>
      </div>
      <p class="small" style="color:var(--ink-2);margin:8px 0 0">${linkify(t.description || "")}</p>
    </div>
    ${t.joined ? `
    <div class="card" style="margin-bottom:16px">
      <b>发帖</b>
      <textarea class="textarea" id="ps-content" placeholder="分享一个经验、问题或笔记…支持换行"></textarea>
      <div class="row" style="justify-content:space-between;margin-top:8px">
        <select class="select" id="ps-comp" style="width:240px">
          <option value="">关联能力项（可选）</option>
          ${comps.items.map((i) => `<option value="${esc(i.code)}">${esc(i.code)} ${esc(i.title)}</option>`).join("")}
        </select>
        <label class="chk"><input type="checkbox" id="ps-ai" checked> 让 AI 助教先答一版</label>
        <button class="btn solid" id="ps-submit">发布</button>
      </div>
    </div>` : `<div class="card" style="margin-bottom:16px"><div class="small muted">加入话题后可以发帖与评论。</div></div>`}
    <div class="card">
      <div class="between"><b>帖子</b><span class="tiny muted">最新在前</span></div>
      ${d.posts.map((p) => `
        <div class="post">
          <div class="who">${esc(p.author)} · ${esc(p.created_at)}${p.competency ? " · " + esc(p.competency) : ""}</div>
          <div class="body">${linkify(p.content)}</div>
          ${p.comments.map((c) => `<div class="cmt"><b>${esc(c.author)}</b>：${linkify(c.content)}</div>`).join("")}
          ${t.joined ? `<div class="row" style="margin-top:8px">
            <input class="input" data-cmt="${p.id}" placeholder="写评论…" style="max-width:420px">
            <button class="btn sm" data-cmt-btn="${p.id}">评论</button>
          </div>` : ""}
        </div>`).join("") || '<div class="empty">还没有帖子，来发第一条</div>'}
    </div>
  `);
  $("#tp-join").onclick = async () => {
    try {
      const r = await api(`/api/community/topics/${id}/join`, { method: "POST" });
      toast(r.joined ? "已加入" : "已退出"); render();
    } catch (e) { toast(e.message, true); }
  };
  const submitPost = async () => {
    try {
      const ai = $("#ps-ai") && $("#ps-ai").checked ? "?ask_ai=1" : "";
      await api(`/api/community/topics/${id}/posts${ai}`, { method: "POST", body: {
        content: $("#ps-content").value.trim(), competency_code: $("#ps-comp").value } });
      toast("已发布" + (ai ? "，AI 助教已回复" : "")); render();
    } catch (e) { toast(e.message, true); }
  };
  if ($("#ps-submit")) $("#ps-submit").onclick = submitPost;
  $$("[data-cmt-btn]").forEach((b) => b.onclick = async () => {
    const pid = b.dataset.cmtBtn;
    const input = $(`[data-cmt="${pid}"]`);
    try {
      await api(`/api/community/posts/${pid}/comments`, { method: "POST",
        body: { content: input.value.trim() } });
      toast("评论已发布"); render();
    } catch (e) { toast(e.message, true); }
  });
}

/* ---------------- 内置 Agent（全站悬浮） ---------------- */
function agentPageInfo() {
  const parts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  return { page: parts[0] || "home", page_id: +parts[1] || 0 };
}

function ensureAgent() {
  if (!S.user) { const f = $("#agent-fab"); if (f) f.style.display = "none"; return; }
  if (!$("#agent-fab")) {
    const fab = document.createElement("button");
    fab.id = "agent-fab"; fab.className = "agent-fab"; fab.textContent = "AI";
    fab.title = "AI 助手";
    document.body.appendChild(fab);
    const panel = document.createElement("div");
    panel.id = "agent-panel"; panel.className = "agent-panel";
    panel.innerHTML = `
      <div class="agent-head">
        <div class="agent-title"><b>AI 助手</b><span id="agent-ctx">页面分析 · 正在读取当前页面…</span></div>
        <button id="agent-close" title="收起">×</button>
      </div>
      <div class="agent-chips" id="agent-chips"></div>
      <div class="agent-insight" id="agent-insight"></div>
      <div class="agent-log" id="agent-log">
        <div class="agent-msg bot">点上面快捷问题，或直接在下面提问。</div>
      </div>
      <div class="agent-input">
        <textarea class="agent-textarea" id="agent-input" rows="2"
          placeholder="如：我下一步学什么？这个岗位我还差什么？"></textarea>
        <button class="btn solid" id="agent-send">发送</button>
      </div>`;
    document.body.appendChild(panel);
  }
}

function agentBubble(text, me) {
  const log = $("#agent-log");
  if (!log) return;
  const div = document.createElement("div");
  div.className = "agent-msg " + (me ? "me" : "bot");
  div.textContent = text;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

function agentRenderInsight(ins) {
  const box = $("#agent-insight");
  if (!box) return;
  if (!ins || !ins.bullets || !ins.bullets.length) { box.innerHTML = ""; box.style.display = "none"; return; }
  box.style.display = "block";
  box.innerHTML = `
    <div class="ai-ins-head">${esc(ins.title)}</div>
    ${ins.summary ? `<div class="ai-sec">结论</div><div class="ai-par">${esc(ins.summary)}</div>` : ""}
    ${(ins.bullets || []).length ? `<div class="ai-sec">关键点</div>
      <ol class="ai-ins-list">${ins.bullets.map((b) => `<li>${esc(b)}</li>`).join("")}</ol>` : ""}
    ${ins.actions && ins.actions.length ? `<div class="ai-sec">建议动作</div>
      <div class="row" style="gap:6px;flex-wrap:wrap">
        ${ins.actions.map((a) => `<a class="btn sm" href="${esc(a.href)}">${esc(a.label)}</a>`).join("")}
      </div>` : ""}`;
}

async function agentFetchInsight(force) {
  const { page, page_id } = agentPageInfo();
  const key = page + ":" + page_id;
  const fab = $("#agent-fab");
  if (!force && S.agentInsight && S.agentInsight.key === key) {
    agentRenderInsight(S.agentInsight.data);
    if (fab) fab.classList.toggle("has-insight", !!(S.agentInsight.data.bullets || []).length);
    return;
  }
  try {
    const ins = await api(`/api/agent/insight?page=${encodeURIComponent(page)}&page_id=${page_id}`);
    S.agentInsight = { key, data: ins };
    agentRenderInsight(ins);
    if (fab) fab.classList.toggle("has-insight", (ins.bullets || []).length > 0);
  } catch (e) {
    agentRenderInsight(null);
  }
}

async function agentLoadContext() {
  const { page, page_id } = agentPageInfo();
  try {
    const c = await api(`/api/agent/context?page=${encodeURIComponent(page)}&page_id=${page_id}`);
    $("#agent-ctx").textContent = "页面分析 · 已读取 " + c.title;
    const chips = $("#agent-chips");
    const pack = S.agentChips && S.agentChips.page === page ? S.agentChips : null;
    const list = (pack && pack.items) || (c.prompts || []).map((p) => ({ label: p, ask: p }));
    if (pack && pack.ctx) $("#agent-ctx").textContent = pack.ctx;
    chips.innerHTML = list.map((x, i) => `<button data-chip="${i}">${esc(x.label)}</button>`).join("");
    $$("[data-chip]", chips).forEach((b) => {
      const it = list[+b.dataset.chip];
      b.onclick = () => {
        if (it && typeof it.run === "function") { it.run(); return; }
        $("#agent-input").value = (it && it.ask) || it.label || "";
        agentSend();
      };
    });
  } catch (e) { $("#agent-ctx").textContent = "AI 助手"; }
}

function agentSetChips(page, items, ctx) { S.agentChips = { page, items: items || [], ctx }; }

async function agentSend() {
  const input = $("#agent-input");
  const msg = input.value.trim();
  if (!msg) return;
  input.value = "";
  agentBubble(msg, true);
  const { page, page_id } = agentPageInfo();
  try {
    const r = await api("/api/agent/ask", { method: "POST", body: { message: msg, page, page_id } });
    agentBubble(r.reply, false);
    if (r.actions && r.actions.length) {
      const wrap = document.createElement("div");
      wrap.className = "row";
      wrap.style.cssText = "gap:6px;flex-wrap:wrap;margin-top:2px";
      r.actions.forEach((a) => {
        const btn = document.createElement("a");
        btn.className = "btn sm";
        btn.href = a.href;
        btn.textContent = a.label;
        wrap.appendChild(btn);
      });
      $("#agent-log").appendChild(wrap);
      $("#agent-log").scrollTop = $("#agent-log").scrollHeight;
    }
  } catch (e) {
    agentBubble("没查到：" + e.message, false);
  }
}

function wireAgent() {
  const fab = $("#agent-fab"), panel = $("#agent-panel");
  if (!fab || !panel) return;
  fab.onclick = () => {
    panel.classList.toggle("open");
    if (panel.classList.contains("open")) {
      agentLoadContext();
      agentFetchInsight();
      fab.classList.remove("has-insight");
      $("#agent-input").focus();
    }
  };
  agentFetchInsight();
  $("#agent-close").onclick = () => panel.classList.remove("open");
  $("#agent-send").onclick = agentSend;
  $("#agent-input").onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); agentSend(); }
  };
}


async function viewCareer(tab) {
  if (!S.user) {
    layout("career", `<div class="login-tip"><h3>登录后查看岗位推荐</h3>
      <p>按你已点亮的能力推荐岗位，并列出还差哪些知识点</p>
      <button class="btn solid" id="tip-login">登录</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  if (tab === "apps") {
    const a = await api("/api/jobs/my/applications");
    layout("career", `
      <div class="section-head" style="margin-top:0"><div><h2>求职申请</h2>
        <p>投递记录与进度；岗位匹配度会随能力证据变化</p></div>
        <a class="btn sm" href="#/jobs">去岗位广场</a></div>
      <div class="row" style="gap:8px;margin-bottom:14px">
        <a class="btn sm" href="#/career">求职推荐</a>
        <a class="btn sm solid" href="#/career/apps">求职申请</a>
      </div>
      <div class="card">${applicationsCard(a)}</div>`);
    return;
  }
  const d = await api("/api/career/recommend");
  const bar = (x) => `<div class="bar"><i style="width:${Math.min(100, x)}%"></i></div>`;
  layout("career", `
    <div class="section-head" style="margin-top:0"><div><h2>求职推荐</h2>
      <p>用能力分推荐岗位；岗位要求逐条对照，AI 提炼你还需要的知识点</p></div>
      <a class="btn sm" href="#/jobs">浏览全部岗位</a></div>\n    <div class="row" style="gap:8px;margin-bottom:14px">\n      <a class="btn sm solid" href="#/career">求职推荐</a>\n      <a class="btn sm" href="#/career/apps">求职申请</a>\n    </div>
    <div class="card" style="margin-bottom:16px;background:linear-gradient(135deg,#fff,#fff5f5)">
      <div class="between" style="flex-wrap:wrap;gap:10px">
        <div>
          <b>你的优势方向</b>
          <div style="margin-top:6px">${d.strengths_direction.map((x) =>
            `<span class="tag red">${esc(x.discipline)} · 平均 ${x.avg} 分 · 覆盖 ${x.coverage}%</span>`).join(" ")}</div>
        </div>
        <div class="small muted" style="max-width:520px">${esc(d.summary || "先完成一些课程和项目，推荐会更准。")}</div>
      </div>
    </div>
    ${d.items.map((j) => `
      <div class="card" style="margin-bottom:14px">
        <div class="between" style="flex-wrap:wrap;gap:10px">
          <div><b style="font-size:16px">${esc(j.title)}</b>
            <div class="tiny muted">${esc(j.company)} · ${esc(j.city)} · ${j.salary_min}-${j.salary_max}K</div></div>
          <div style="text-align:right"><b style="font-size:20px;color:var(--red)">${j.match}%</b>
            <div class="tiny muted">满足 ${j.satisfied}/${j.required} 项</div></div>
        </div>
        <div style="margin-top:10px">${bar(j.match)}</div>
        <div class="grid" style="grid-template-columns:1fr 1fr;gap:14px;margin-top:12px">
          <div><b class="small">已具备</b>
            <div style="margin-top:6px">${j.strengths.map((s) => `<span class="tag green">${esc(s.title)} ${s.have}</span>`).join(" ") || '<span class="small muted">暂无</span>'}</div></div>
          <div><b class="small">需要补齐的知识点</b>
            <div style="margin-top:6px">${j.gaps.map((g) => `<span class="tag line" title="${esc(g.status)}">${esc(g.title)} ${g.have}/${g.required}</span>`).join(" ") || '<span class="tag green">全部满足</span>'}</div></div>
        </div>
        ${j.courses.length ? `<div class="tiny muted" style="margin-top:8px">建议学习：${j.courses.map((c) => `<a href="#/course/${c.id}" style="color:var(--red)">《${esc(c.title)}》</a>`).join("、")} · 约 ${j.hours} 学时</div>` : ""}
        <div class="row" style="justify-content:flex-end;margin-top:8px">
          <button class="btn sm" data-view="${j.job_id}">看岗位要求</button>
          <button class="btn sm" data-iv="${j.job_id}">模拟面试</button>
          <button class="btn sm solid" data-plan="${j.job_id}">按这个岗位生成路径</button>
        </div>
      </div>`).join("") || '<div class="empty">暂无开放岗位</div>'}
  `);
  $$("[data-plan]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/path", { method: "POST", body: { target_type: "job",
        target_id: +b.dataset.plan, weekly_hours: 6 } });
      toast("已按岗位生成路径"); location.hash = "#/path";
    } catch (e) { toast(e.message, true); }
  });
  $$("[data-view]").forEach((b) => b.onclick = () => { location.hash = "#/jobs"; });
  $$("[data-iv]").forEach((b) => b.onclick = async () => {
    try {
      const st = await api("/api/interview/start", { method: "POST", body: { job_id: +b.dataset.iv } });
      S.iv = { state: st, t0: Date.now() };
      location.hash = "#/interview";
      render();
    } catch (e) { toast(e.message, true); }
  });
}


async function viewChain() {
  if (!S.user) {
    layout("chain", `<div class="login-tip"><h3>登录后查看知识图谱</h3>
      <button class="btn solid" id="tip-login">登录</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const d = await api("/api/chain");
  const DISC = ["软件", "AI", "硬件", "系统云"];
  const byDisc = {};
  d.nodes.forEach((n) => { (byDisc[n.discipline] = byDisc[n.discipline] || []).push(n); });
  const avail = DISC.filter((x) => byDisc[x] && byDisc[x].length);
  const disc = S.chainDisc && avail.includes(S.chainDisc) ? S.chainDisc : avail[0];
  S.chainDisc = disc;
  const nodes = byDisc[disc];
  const byCode = Object.fromEntries(d.nodes.map((n) => [n.code, n]));
  const label = { lit: "已点亮", open: "可点亮", locked: "未解锁" };

  const levels = [...new Set(nodes.map((n) => n.depth))].sort((a, b) => a - b);
  const pos = {};
  const NW = 210, NH = 66, GAPY = 96, BASE_W = 1150, GAPX_MIN = 280;
  const rowsMax = Math.max(...levels.map((dep) => nodes.filter((n) => n.depth === dep).length));
  const H = Math.max(340, 40 + (rowsMax - 1) * GAPY + NH + 40);
  const cols = Math.max(1, levels.length);
  const W = Math.max(BASE_W, 60 + (cols - 1) * GAPX_MIN + NW + 60);
  const colX = (i) => cols <= 1 ? 30 : Math.round(30 + i * (W - NW - 60) / (cols - 1));
  levels.forEach((dep, di) => {
    const row = nodes.filter((n) => n.depth === dep);
    const startY = (H - ((row.length - 1) * GAPY + NH)) / 2;
    row.forEach((n, i) => { pos[n.code] = { x: colX(di), y: Math.round(startY + i * GAPY) }; });
  });
  const edges = [];
  nodes.forEach((n) => {
    (n.prereqs || []).forEach((p) => {
      if (!pos[p.code]) return;
      const a = pos[p.code], b = pos[n.code];
      const x1 = a.x + NW, y1 = a.y + NH / 2, x2 = b.x, y2 = b.y + NH / 2;
      const dx = Math.max(40, (x2 - x1) / 2);
      edges.push(`<path d="M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}"
        fill="none" stroke="${n.state === "lit" ? "#e5a0a0" : "#e5e7eb"}" stroke-width="1.8" marker-end="url(#kg-arrow)"/>`);
    });
  });
  const nodeSvg = nodes.map((n) => {
    const q = pos[n.code];
    const short = n.title.length > 14 ? n.title.slice(0, 14) + "…" : n.title;
    const fill = n.state === "lit" ? "#fff5f5" : n.state === "open" ? "#fffdf6" : "#fafafa";
    const stroke = n.state === "lit" ? "#e0a3a3" : n.state === "open" ? "#f59e0b" : "#e5e7eb";
    return `<g class="kg-node" data-code="${n.code}" transform="translate(${q.x},${q.y})" style="cursor:pointer">
      <rect width="${NW}" height="${NH}" rx="10" fill="${fill}" stroke="${stroke}" stroke-width="1.4"/>
      <text x="14" y="26" font-size="14" font-weight="600" fill="#1f2937">${esc(short)}</text>
      <text x="14" y="48" font-size="11.5" fill="#6b7280">${esc(n.level)} · ${n.score} 分 · ${label[n.state]}</text>
    </g>`;
  }).join("");

  layout("chain", `
    <div class="kg-head"><div><h2>知识图谱</h2>
      <p class="small muted">点节点看详情：缺什么前置、学完解锁什么、直接去学</p></div>
      <div class="row" style="gap:8px">
        <button class="btn sm" id="kg-back">← 返回</button>
      </div></div>
    <div class="kg-layout">
      <aside class="kg-rail">
        <div class="tiny muted" style="padding:0 4px 6px">方向</div>
        ${avail.map((x) => {
          const ls = byDisc[x];
          const lit = ls.filter((n) => n.state === "lit").length;
          return `<button class="kg-dir ${x === disc ? "on" : ""}" data-disc="${x}">
            <span>${x}</span><span class="tiny">${lit}/${ls.length}</span></button>`;
        }).join("")}
      </aside>
      <section class="kg-main">
        <div class="kg-canvas" id="kg-canvas">
          <svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
            <defs><marker id="kg-arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
              <path d="M0,0 L6,3 L0,6" fill="#cbd5e1"/></marker></defs>
            ${edges.join("")}
            ${nodeSvg}
          </svg>
        </div>
        <div class="tiny muted" style="margin-top:8px">${disc}方向 · ${nodes.length} 个知识点 · 节点多时可上下左右滚动查看</div>
      </section>
    </div>
  `);

  $("#kg-back").onclick = () => {
    if (history.length > 1) history.back();
    else location.hash = "#/workbench";
  };
  $$("[data-disc]").forEach((b) => b.onclick = () => { S.chainDisc = b.dataset.disc; render(); });
  $$(".kg-node").forEach((g) => g.onclick = () => chainNodeModal(byCode[g.dataset.code], byCode, d.nodes));
}

function chainNodeModal(n, byCode, all) {
  if (!n) return;
  const label = { lit: "已点亮", open: "可点亮", locked: "未解锁" };
  const missing = (n.prereqs || []).filter((p) => !p.lit);
  const children = all.filter((x) => (x.prereqs || []).some((p) => p.code === n.code));
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <div class="between" style="margin-bottom:6px">
        <div><b style="font-size:18px">${esc(n.title)}</b>
          <div class="tiny muted" style="margin-top:2px">${esc(n.code)} · ${esc(n.level)} · ${n.score} 分</div></div>
        <span class="tag ${n.state === "lit" ? "red" : ""}">${label[n.state]}</span>
      </div>
      <p class="small" style="margin:8px 0 10px">${esc(n.desc || "暂无说明")}</p>
      <div class="ai-sec">缺少的前置</div>
      ${missing.length
        ? `<ul class="ai-ins-list">${missing.map((p) => `<li>${esc(p.title)}（${p.score} 分）
            ${byCode[p.code] && byCode[p.code].learn ? `<a href="#/lesson/${byCode[p.code].learn.lesson_id}" data-go>去补</a>` : ""}</li>`).join("")}</ul>`
        : '<div class="small" style="color:#16a34a">前置已满足，可以直接学</div>'}
      <div class="ai-sec" style="margin-top:10px">学完可解锁</div>
      ${children.length
        ? `<ul class="ai-ins-list">${children.map((c) => `<li>${esc(c.title)}<span class="tiny muted"> · ${esc(c.level)}</span></li>`).join("")}</ul>`
        : '<div class="small muted">暂无后续节点</div>'}
      <div class="row" style="justify-content:flex-end;gap:8px;margin-top:14px">
        <button class="btn ghost" data-close>关闭</button>
        ${n.learn ? `<a class="btn solid" href="#/lesson/${n.learn.lesson_id}" data-go>去学这一节：${esc(n.learn.lesson_title)}</a>`
          : '<span class="tiny muted">暂无可直接学习的课时</span>'}
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $$("[data-close]", mask).forEach((b) => b.onclick = close);
  $$("[data-go]", mask).forEach((a) => a.onclick = close);
}

async function profileSetup() {
  $$(".modal-mask").forEach((m) => m.remove());
  const d = await api("/api/profile/options");
  let level = S.user.level || "beginner";
  let primary = S.user.primary_discipline || "软件";
  let secondary = new Set(S.user.secondary || []);
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:14px">
        <div><b style="font-size:18px">先定个起点和方向</b>
          <div class="tiny muted">这会影响推荐课程与路径（之后可在档案页修改）</div></div>
        <button class="btn sm ghost" data-close>稍后</button>
      </div>
      <b class="small">我的起点</b>
      <div class="onboard-grid" style="margin:8px 0 16px" id="lv-box">
        ${d.levels.map((l) => `<div class="lv-card ${l.code === level ? "on" : ""}" data-lv="${esc(l.code)}">
          <b>${esc(l.name)}</b><span>${esc(l.desc)}</span></div>`).join("")}
      </div>
      <b class="small">主学科</b>
      <div style="margin:8px 0 14px" id="pr-box">
        ${d.disciplines.map((x) => `<span class="chk ${x.code === primary ? "on" : ""}" data-pr="${esc(x.code)}">${esc(x.emoji)} ${esc(x.name)}</span>`).join("")}
      </div>
      <b class="small">辅学科（可多选，打造多领域画像）</b>
      <div style="margin:8px 0 18px" id="sc-box">
        ${d.disciplines.map((x) => `<span class="chk ${secondary.has(x.code) ? "on" : ""}" data-sc="${esc(x.code)}">${esc(x.name)}</span>`).join("")}
      </div>
      <div class="row" style="justify-content:flex-end">
        <button class="btn ghost" data-close>以后再说</button>
        <button class="btn solid" id="ps-save">保存并开始</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $$("[data-close]", mask).forEach((b) => b.onclick = close);
  $$("[data-lv]", mask).forEach((b) => b.onclick = () => {
    level = b.dataset.lv;
  });
  $$("[data-pr]", mask).forEach((b) => b.onclick = () => {
    primary = b.dataset.pr;
    secondary.delete(primary);
    $$("[data-pr]", mask).forEach((x) => x.classList.toggle("on", x === b));
    $$("[data-sc]", mask).forEach((x) => x.classList.toggle("on", secondary.has(x.dataset.sc)));
  });
  $$("[data-sc]", mask).forEach((b) => b.onclick = () => {
    const code = b.dataset.sc;
    if (code === primary) { toast("主学科不能同时作为辅学科", true); return; }
    if (secondary.has(code)) secondary.delete(code); else secondary.add(code);
    b.classList.toggle("on", secondary.has(code));
  });
  $("#ps-save", mask).onclick = async () => {
    try {
      const r = await api("/api/profile", { method: "PATCH", body: {
        level, primary_discipline: primary, secondary: [...secondary] } });
      S.user.level = r.level; S.user.primary_discipline = r.primary;
      S.user.secondary = r.secondary;
      close(); toast("画像已保存"); render();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------------- 我的申请 ---------------- */
function applicationsCard(d) {
  const label = { pending: "已投递，待处理", viewed: "已查看", interview: "邀请面试", rejected: "未通过" };
  return d.items.map((x) => `
    <div class="between" style="padding:12px 0;border-bottom:1px solid #f2f2f2">
      <div><b>${esc(x.title)}</b>
        <div class="tiny muted">${esc(x.company)} · ${esc(x.city || "")} · 投递 ${esc(x.application.created_at)}</div>
        ${x.application.note ? `<div class="tiny muted">附言：${esc(x.application.note)}</div>` : ""}</div>
      <div style="text-align:right">
        <span class="tag ${x.application.status === "interview" ? "green" : x.application.status === "rejected" ? "line" : "red"}">
          ${label[x.application.status] || x.application.status}</span>
        <div class="tiny muted">投递时匹配度 ${x.application.match_snapshot ?? 0}%</div>
      </div>
    </div>`).join("") || '<div class="empty">还没有投递记录，去「岗位」看看</div>';
}
async function viewProjects(id) {
  if (id) return viewProjectDetail(id);
  const d = await api("/api/projects");
  layout("practice", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>项目实战</h2>
      <p>一个项目整合多个能力项：交付物通过教师审核后，直接变成能力证据和积分</p></div>
      <div class="col" style="align-items:flex-end">${practiceTabs("projects")}</div>
    </div>
    <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(340px,1fr))">
      ${d.items.map((p) => `
        <div class="topic" data-project="${p.id}">
          <div class="head"><span class="em">${esc(p.emoji)}</span>
            <div><h3>${esc(p.title)}</h3>
              <div class="tiny muted">${esc(p.difficulty)} · ${p.hours}h · ${esc(p.team_size)} · 综合 ${p.comp_count} 项能力</div></div></div>
          <div class="desc">${esc(p.subtitle)}</div>
          <div class="foot"><span>${p.participants} 人参与</span>
            <span>${p.tags.slice(0, 3).map((x) => "#" + esc(x)).join(" ")}</span></div>
        </div>`).join("")}
    </div>`);
  $$("[data-project]").forEach((el) => el.onclick = () => { location.hash = "#/projects/" + el.dataset.project; });
}

async function viewProjectDetail(id) {
  if (!S.user) { needLogin(); return; }
  const d = await api("/api/projects/" + id);
  const mine = d.my;
  const approved = d.tasks.every((t) => t.submissions.some((s) => s.status === "approved"));
  layout("practice", `
    <div class="small muted" style="margin-bottom:10px"><a href="#/projects">项目实战</a> / ${esc(d.title)}</div>
    <div class="card" style="margin-bottom:16px">
      <div class="between">
        <div><h2 style="margin:0;font-size:22px">${esc(d.emoji)} ${esc(d.title)}</h2>
          <div class="small muted">${esc(d.subtitle)} · ${esc(d.difficulty)} · ${d.hours}h · ${esc(d.team_size)}</div></div>
        ${!mine ? '<button class="btn solid" id="pj-enroll">报名项目</button>'
          : `<span class="tag ${mine.status === "approved" ? "green" : "red"}">${
              mine.status === "approved" ? "已通过 · " + mine.score + " 分" : mine.status === "submitted" ? "已提交，待审核" : "进行中"}</span>`}
      </div>
      <p class="small" style="margin:12px 0 0;color:var(--ink-2)">${esc(d.scenario)}</p>
      <div style="margin-top:10px">${d.competencies.map((c) =>
        `<span class="tag line">${esc(c.code)} ${esc(c.title)} +${c.weight}</span>`).join(" ")}</div>
      ${mine && mine.reviewer_note ? `<div class="quiz-explain" style="margin-top:10px">审核意见：${esc(mine.reviewer_note)}</div>` : ""}
    </div>
    <div class="card">
      <div class="between"><b>交付任务</b>
        <span class="row" style="gap:8px;align-items:center">
          <a class="btn sm" href="#/hardware?project=${id}&title=${encodeURIComponent(d.title)}">工程材料提交</a>
          <span class="tiny muted">${approved ? "全部通过，项目已生成能力证据" : "逐项提交，教师逐项审核"}</span>
        </span></div>
      <div style="margin-top:12px">
        ${d.tasks.map((t) => {
          const sub = t.submissions[t.submissions.length - 1];
          return `<div style="padding:12px 0;border-bottom:1px solid #f2f2f2">
            <div class="between"><b class="small">${t.order}. ${esc(t.title)}</b>
              ${sub ? `<span class="tag ${sub.status === "approved" ? "green" : sub.status === "rejected" ? "red" : "line"}">${
                sub.status === "approved" ? "已通过" : sub.status === "rejected" ? "需修改" : "待审核"}</span>` : ""}</div>
            <div class="tiny muted">${esc(t.desc || "")} · ${esc(t.deliverable)}</div>
            ${sub ? `<div class="small" style="margin:6px 0;background:#fafafa;padding:8px;border-radius:4px">
              ${esc(sub.content)}${sub.url ? ` · <a href="${esc(sub.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--red)">链接</a>` : ""}
              ${sub.feedback ? `<div class="tiny muted">反馈：${esc(sub.feedback)}</div>` : ""}</div>` : ""}
            ${mine && mine.status !== "approved" ? `<div class="row" style="margin-top:6px;align-items:flex-start;gap:6px">
              <textarea class="textarea" data-content="${t.id}" rows="2" style="flex:1" placeholder="写交付说明，或粘贴链接"></textarea>
              <input class="input" data-url="${t.id}" placeholder="https://（可选）" style="width:200px">
              <button class="btn sm solid" data-submit="${t.id}">提交</button>
            </div>` : ""}
          </div>`;
        }).join("")}
      </div>
    </div>`);
  const en = $("#pj-enroll");
  if (en) en.onclick = async () => {
    try { await api(`/api/projects/${id}/enroll`, { method: "POST" }); toast("已报名，开始做任务吧"); render(); }
    catch (e) { toast(e.message, true); }
  };
  $$("[data-submit]").forEach((b) => b.onclick = async () => {
    const tid = b.dataset.submit;
    try {
      await api(`/api/projects/${id}/submit`, { method: "POST", body: {
        task_id: +tid, content: $(`[data-content="${tid}"]`).value.trim(),
        url: $(`[data-url="${tid}"]`).value.trim() } });
      toast("已提交，等待教师审核"); render();
    } catch (e) { toast(e.message, true); }
  });
}

/* ---------------- 刷题与好友 PK ---------------- */
const EYE_ON = `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/></svg>`;
const EYE_OFF = `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>`;
const COPY_ICON = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`;
async function viewBattle(code) {
  if (!S.user) {
    layout("practice", `<div class="login-tip"><h3>登录后开始刷题 / PK</h3>
      <p>随机抽题、限时作答；和同学同题对战，比分数也比速度</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  if (code) return battleRoom(code);
  const hist = await api("/api/battle/history");
  layout("practice", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>刷题 · 好友 PK</h2>
      <p>从题库随机抽题；PK 同题同顺序，分数相同比用时</p></div>
      <div class="col" style="align-items:flex-end;gap:8px">${practiceTabs("battle")}
        </div></div>
    <div class="grid" style="grid-template-columns:1fr 1fr">
      <div class="card">
        <b>快速刷题</b>
        <div class="tiny muted">选范围，随机抽题，做完立刻出分</div>
        <div class="col" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <select class="select" id="bt-topic">
            <option value="all">综合（全部学科）</option>
            ${["软件", "AI", "硬件", "系统云"].map((x) => `<option value="disc:${x}">${x}</option>`).join("")}
          </select>
          <div class="row" style="gap:8px;align-items:center">
            <span class="small muted">题量</span>
            <input class="input" id="bt-count" type="number" min="3" max="100" value="${S.soloCount || 5}" style="width:92px">
            <span class="tiny muted">题（3–100）</span>
          </div>
          <div class="row" style="gap:6px">
            <span class="small muted">限时</span>
            <select class="select" id="bt-time" style="max-width:140px">
              <option value="0">不限时</option>
              <option value="5">5 分钟</option>
              <option value="10">10 分钟</option>
              <option value="15">15 分钟</option>
            </select>
          </div>
          <button class="btn solid" id="bt-start">开始刷题</button>
        </div>
      </div>
      <div class="card">
        <b>好友 PK</b>
        <div class="tiny muted">建房后把邀请码发给同学，两人答同一套题</div>
        <div class="col" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <select class="select" id="pk-topic">
            <option value="all">综合（全部学科）</option>
            ${["软件", "AI", "硬件", "系统云"].map((x) => `<option value="disc:${x}">${x}</option>`).join("")}
          </select>
          <div class="row" style="gap:8px;align-items:center">
            <span class="small muted">题量</span>
            <input class="input" id="pk-count" type="number" min="3" max="100" value="${S.pkCount || 5}" style="width:92px">
            <span class="tiny muted">题（3–100）</span>
          </div>
          <div class="row" style="gap:6px">
            <span class="small muted">限时</span>
            <select class="select" id="pk-time" style="max-width:140px">
              <option value="0">不限时</option>
              <option value="5">5 分钟</option>
              <option value="10">10 分钟</option>
              <option value="15">15 分钟</option>
            </select>
          </div>
          <button class="btn solid" id="pk-create">创建 PK 房间</button>
          <div class="row"><input class="input" id="pk-join-code" placeholder="输入邀请码加入" style="max-width:220px">
            <button class="btn" id="pk-join">加入</button></div>
          ${S.pkRoom ? `
          <div class="pk-code-box">
            <span class="small muted">房间号</span>
            <b id="pk-code-show">${S.pkCodeHide ? "••••••••" : esc(S.pkRoom)}</b>
            <button class="icon-btn" id="pk-eye" title="${S.pkCodeHide ? "显示房间号" : "隐藏房间号"}">${S.pkCodeHide ? EYE_OFF : EYE_ON}</button>
            <button class="icon-btn" id="pk-copy" title="复制房间号">${COPY_ICON}</button>
            <a class="btn sm" href="#/battle/${esc(S.pkRoom)}">进入房间</a>
          </div>
          <div class="tiny muted">双击房间号也可以复制</div>` : ""}
        </div>
      </div>
    </div>
    <div class="card" style="margin-top:16px">
      <b>我的对战记录</b>
      <div style="margin-top:8px">
        ${hist.items.map((h) => `
          <div class="between small" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
            <span><a href="#/battle/${h.code}" style="color:var(--red)">${h.code}</a>
              · ${esc(h.topic)} · 我 ${h.done ? h.my_score + "/" + h.total : "未交卷"} · ${h.seconds}s
              ${h.opponents.map((o) => `｜对手 ${esc(o.name)} ${o.done ? o.score + "/" + h.total : "未交卷"}`).join("")}</span>
            <span class="tag ${h.status === "done" ? "green" : "line"}">${h.status === "done" ? "已结束" : "进行中"}</span>
          </div>`).join("") || '<div class="small muted">还没有记录，先来一局</div>'}
      </div>
    </div>
  `);
  const clampCount = (v) => Math.min(100, Math.max(3, +v || 5));
const copyCode = () => {
    if (!S.pkRoom) return;
    let ok = false;
    const ta = document.createElement("textarea");
    ta.value = S.pkRoom;
    ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { ok = document.execCommand("copy"); } catch (e) {}
    ta.remove();
    try { if (navigator.clipboard) navigator.clipboard.writeText(S.pkRoom).catch(() => {}); } catch (e) {}
    toast(ok ? "房间号已复制：" + S.pkRoom : "复制失败，请手动选择房间号");
  };
  const parse = (v) => v.startsWith("disc:") ? { kind: "discipline", ref: v.slice(5) } : { kind: "all", ref: "" };
  const start = async (count) => {
    const t = parse($("#bt-topic").value);
    try {
      const r = await api("/api/battle/rooms", { method: "POST", body: {
        topic_kind: t.kind, topic_ref: t.ref, count,
        time_limit: +$("#bt-time").value || 0 } });
      location.hash = "#/battle/" + r.code;
    } catch (e) { toast(e.message, true); }
  };
  $("#bt-start").onclick = () => {
    S.soloCount = clampCount($("#bt-count").value);
    start(S.soloCount);
  };
  $("#pk-create").onclick = async () => {
    const t = parse($("#pk-topic").value);
    S.pkCount = clampCount($("#pk-count").value);
    try {
      const r = await api("/api/battle/rooms", { method: "POST", body: {
        topic_kind: t.kind, topic_ref: t.ref, count: S.pkCount,
        time_limit: +$("#pk-time").value || 0 } });
      S.pkRoom = r.code;
      S.pkCodeHide = false;
      toast("房间已创建，房间号 " + r.code);
      render();
    } catch (e) { toast(e.message, true); }
  };
  $("#pk-join").onclick = () => {
    const c = $("#pk-join-code").value.trim().toUpperCase();
    if (c) location.hash = "#/battle/" + c;
  };
  const eye = $("#pk-eye");
  if (eye) eye.onclick = () => { S.pkCodeHide = !S.pkCodeHide; render(); };
  const cp = $("#pk-copy");
  if (cp) cp.onclick = copyCode;
  const show = $("#pk-code-show");
  if (show) show.ondblclick = copyCode;
  const cc = $("#bt-count");
  if (cc) cc.onchange = () => { S.soloCount = clampCount(cc.value); };
  const pc = $("#pk-count");
  if (pc) pc.onchange = () => { S.pkCount = clampCount(pc.value); };
}

async function battleRoom(code) {
  if (window.__battleTimer) { clearInterval(window.__battleTimer); window.__battleTimer = null; }
  const d = await api("/api/battle/rooms/" + code);
  const me = d.me;
  const joined = !!me;
  const result = (S.battleResult && S.battleResult.room.code === code) ? S.battleResult : null;
  if (!S.battleState || S.battleState.code !== code) {
    S.battleState = { code, idx: 0, answers: {}, feedback: null, seconds: 0 };
  }
  const st = S.battleState;
  const qs = d.questions;
  const total = qs.length;

  let body = "";
  if (!joined) {
    body = `<div class="card"><b>${esc(d.topic)}</b>
      <p class="small muted">${d.count} 道题 · 已有 ${d.players.length} 人加入</p>
      <button class="btn solid" id="bt-join">加入这场 PK</button></div>`;
  } else if (me.done) {
    const rank = result ? result.rank : d.players.slice().sort((a, b) => b.score - a.score)
      .map((p) => ({ name: p.name, score: p.score, pct: p.pct, seconds: p.seconds }));
    body = `<div class="card">
      <div class="between"><b>本场结果</b><span class="tag red">${esc(d.topic)} · ${d.code}</span></div>
      <div class="grid g3" style="margin:14px 0">
        <div class="stat"><b>${me.score}/${me.total}</b><span>我的得分</span></div>
        <div class="stat"><b>${me.seconds}s</b><span>用时</span></div>
        <div class="stat"><b>${d.status === "done" ? "已结束" : "等待对手"}</b><span>状态</span></div>
      </div>
      ${rank.map((p, i) => `<div class="between small" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
        <span>${["🥇", "🥈", "🥉"][i] || i + 1} ${esc(p.name)}</span>
        <span>${p.score}/${total} 题 · 正确率 ${p.pct ?? Math.round(p.score / total * 100)}% · ${p.seconds}s</span></div>`).join("")}
      ${result ? result.details.map((x, i) => `<div class="quiz-explain">第 ${i + 1} 题
        ${x.correct ? "✅ 答对" : "❌ 答错，正确答案 " + "ABCD"[x.answer]}：${esc(x.explanation || "")}</div>`).join("") : ""}
      <div class="row" style="margin-top:12px;justify-content:flex-end">
        <a class="btn" href="#/battle">再来一局</a>
        ${d.status !== "done" ? '<span class="small muted" style="align-self:center">对手交卷后自动刷新…</span>' : ""}
      </div>
    </div>`;
  } else if (st.feedback) {
    const f = st.feedback;
    body = `<div class="card">
      <div class="between"><b>第 ${st.idx + 1}/${total} 题 · 已提交</b>
        <span class="tag ${f.correct ? "green" : "red"}">${f.correct ? "✅ 回答正确" : "❌ 回答错误"}</span></div>
      <div class="quiz-q" style="border:0"><div class="stem" style="font-size:15px">${esc(qs[st.idx].stem)}</div></div>
      <div class="quiz-explain">
        ${f.correct ? "答对了。" : `正确答案：${"ABCD"[f.answer]}。`}
        ${esc(f.explanation || "")}
        <div class="tiny muted" style="margin-top:4px">本题已锁定，不能修改；${st.idx + 1 < total ? "继续下一题" : "这是最后一题"}</div>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px">
        <button class="btn solid" id="bt-next">${st.idx + 1 < total ? "下一题 →" : "交卷看排名"}</button>
      </div>
    </div>`;
  } else {
    const q = qs[st.idx];
    body = `<div class="card">
      <div class="between"><b>第 ${st.idx + 1}/${total} 题</b>
        <span class="row" style="gap:8px">
          <span class="tiny muted">${esc(d.topic)}</span>
          <span class="tag red" id="bt-q-timer">30s</span>
        </span></div>
      <div class="quiz-q" style="border:0;padding-top:10px">
        <div class="stem" style="font-size:15.5px">${esc(q.stem)}</div>
        ${q.options.map((op, oi) => `
          <label class="quiz-opt"><input type="radio" name="bq" value="${oi}" data-opt>
            <span>${String.fromCharCode(65 + oi)}. ${esc(op)}</span></label>`).join("")}
      </div>
      <div class="row" style="justify-content:space-between;margin-top:10px">
        <span class="tiny muted">提交后立即判对错，不能修改</span>
        <button class="btn solid" id="bt-submit" disabled>提交本题</button>
      </div>
    </div>`;
  }

  layout("practice", `
    <div class="small muted" style="margin-bottom:10px"><a href="#/battle">刷题</a> / ${esc(d.topic)} · ${d.code}</div>
    ${body}
    <div class="small muted" style="margin-top:10px">邀请码 <b>${d.code}</b>
      ${d.players.length < 2 && d.status !== "done" ? "· 发给同学加入" : ""}</div>
  `);
  const joinBtn = $("#bt-join");
  if (joinBtn) joinBtn.onclick = async () => {
    try { await api(`/api/battle/rooms/${code}/join`, { method: "POST" }); render(); }
    catch (e) { toast(e.message, true); }
  };
  if (joined && !me.done && !st.feedback) {
    const q = qs[st.idx];
    $$("[data-opt]").forEach((r) => r.onchange = () => { $("#bt-submit").disabled = false; });
    const doSubmit = async () => {
      const sel = document.querySelector('input[name="bq"]:checked');
      const pick = sel ? +sel.value : -1;
      try {
        const r = await api(`/api/battle/rooms/${code}/answer`, {
          method: "POST", body: { qid: q.id, pick, seconds: 0 } });
        st.answers[q.id] = pick;
        st.feedback = r;
        S.battleResult = null;
        render();
      } catch (e) { toast(e.message, true); }
    };
    $("#bt-submit").onclick = doSubmit;
    let left = 30;
    const tick = () => {
      const el = $("#bt-q-timer");
      if (!el) return;
      el.textContent = left + "s";
      if (left <= 0) {
        clearInterval(window.__battleTimer);
        doSubmit();
        return;
      }
      left -= 1;
    };
    tick();
    window.__battleTimer = setInterval(tick, 1000);
  }
  const nextBtn = $("#bt-next");
  if (nextBtn) nextBtn.onclick = async () => {
    if (st.idx + 1 < total) {
      st.idx += 1; st.feedback = null; render(); return;
    }
    try {
      const r = await api(`/api/battle/rooms/${code}/submit`, {
        method: "POST", body: { answers: st.answers, seconds: 0 } });
      S.battleResult = r;
      S.battleState = null;
      render();
    } catch (e) { toast(e.message, true); }
  };
  if (me && me.done && d.status !== "done") {
    window.__battleTimer = setInterval(() => { if (location.hash === "#/battle/" + code) render(); }, 5000);
  }
}
/* ---------------- 目标引导（Duolingo 式三步） ---------------- */
async function goalOnboarding() {
  $$(".modal-mask").forEach((m) => m.remove());
  const opt = await api("/api/goals/options");
  const st = {
    step: 1, goal: S.user.goal || "job", hours: S.user.weekly_hours || 6,
    level: S.user.level || "beginner",
    primary: S.user.primary_discipline || "软件",
    secondary: new Set(S.user.secondary || []),
  };
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });

  const draw = () => {
    const total = 3;
    const dots = Array.from({ length: total }, (_, i) =>
      `<span style="display:inline-block;width:26px;height:4px;border-radius:2px;margin-right:6px;background:${i < st.step ? "var(--red)" : "#eee"}"></span>`).join("");
    let body = "";
    if (st.step === 1) {
      body = `<b>你为什么学？</b><div class="tiny muted">选一个，我们会据此给你设目标</div>
        <div class="onboard-grid" style="grid-template-columns:1fr 1fr;margin-top:12px">
          ${opt.goals.map((g) => `<div class="opt-card ${st.goal === g.code ? "on" : ""}" data-goal="${g.code}">
            <b>${esc(g.name)}</b><span>${esc(g.desc)}</span></div>`).join("")}
        </div>`;
    } else if (st.step === 2) {
      body = `<b>每周能投入多少时间？</b><div class="tiny muted">别贪多，能坚持的量才是好目标</div>
        <div style="margin-top:12px">
          ${opt.weekly_presets.map((h) => `<span class="chk ${st.hours === h ? "on" : ""}" data-hours="${h}">每周 ${h} 小时</span>`).join("")}
        </div>
        <div class="field" style="margin-top:10px"><label>自定义</label>
          <input class="input" id="go-hours" type="number" min="1" max="40" value="${st.hours}"></div>`;
    } else {
      body = `<b>你的起点和方向</b>
        <div class="onboard-grid" style="margin:8px 0 12px">
        ${opt.levels.map((l) => `<div class="lv-card ${l.code === st.level ? "on" : ""}" data-lv="${esc(l.code)}">
            <b>${esc(l.name)}</b><span>${esc(l.desc)}</span></div>`).join("")}
        </div>
        <b class="small">主学科</b>
        <div style="margin:6px 0 10px">${opt.disciplines.map((d) =>
          `<span class="chk ${st.primary === d.code ? "on" : ""}" data-pr="${esc(d.code)}">${esc(d.emoji)} ${esc(d.name)}</span>`).join("")}</div>
        <b class="small">辅学科（多领域，可多选）</b>
        <div style="margin:6px 0 4px">${opt.disciplines.map((d) =>
          `<span class="chk ${st.secondary.has(d.code) ? "on" : ""}" data-sc="${esc(d.code)}">${esc(d.name)}</span>`).join("")}</div>`;
    }
    mask.innerHTML = `
      <div class="modal wide">
        <div class="between" style="margin-bottom:14px">
          <div class="tiny muted">${dots} 第 ${st.step}/3 步</div>
          <button class="btn sm ghost" data-close>稍后</button>
        </div>
        ${body}
        <div class="row" style="justify-content:space-between;margin-top:18px">
          ${st.step > 1 ? '<button class="btn ghost" data-prev>上一步</button>' : "<span></span>"}
          <button class="btn solid" data-next>${st.step < 3 ? "下一步" : "生成我的目标"}</button>
        </div>
      </div>`;
    const markDone = () => {
      S.user.onboard_done = 1;
      api("/api/profile/onboard-done", { method: "POST" }).catch(() => {});
    };
    const closeAndDone = () => { markDone(); close(); };
    $$("[data-close]", mask).forEach((b) => b.onclick = closeAndDone);
    const prev = $("[data-prev]", mask); if (prev) prev.onclick = () => { st.step--; draw(); };
    $("[data-next]", mask).onclick = async () => {
      if (st.step === 2) {
        const v = +$("#go-hours", mask).value || 6;
        st.hours = Math.max(1, Math.min(40, v));
      }
      if (st.step < 3) { st.step++; draw(); return; }
      try {
        const r = await api("/api/goals/setup", { method: "POST", body: {
          goal: st.goal, weekly_hours: st.hours, level: st.level,
          primary: st.primary, secondary: [...st.secondary] } });
        S.user.goal = r.goal; S.user.weekly_hours = r.weekly_hours;
        S.user.level = st.level; S.user.primary_discipline = st.primary;
        S.user.secondary = [...st.secondary];
        closeAndDone();
        toast(`目标已生成：${r.total_weeks} 周 · ${r.steps_count} 门课，从第一门开始吧`);
        location.hash = "#/goals"; render();
      } catch (e) { toast(e.message, true); }
    };
    $$("[data-goal]", mask).forEach((b) => b.onclick = () => { st.goal = b.dataset.goal; draw(); });
    $$("[data-hours]", mask).forEach((b) => b.onclick = () => { st.hours = +b.dataset.hours; $("#go-hours", mask).value = st.hours; draw(); });
  $$("[data-lv]", mask).forEach((b) => b.onclick = () => { st.level = b.dataset.lv; draw(); });
    $$("[data-pr]", mask).forEach((b) => b.onclick = () => { st.primary = b.dataset.pr; st.secondary.delete(st.primary); draw(); });
    $$("[data-sc]", mask).forEach((b) => b.onclick = () => {
      const c = b.dataset.sc;
      if (c === st.primary) { toast("主学科不能同时作为辅学科", true); return; }
      if (st.secondary.has(c)) st.secondary.delete(c); else st.secondary.add(c);
      draw();
    });
  };
  draw();
}





/* ---------------- 课堂页（学习通式左栏） ---------------- */
async function viewClassroom(cid) {
  const [d, vids] = await Promise.all([
    api(`/api/courses/${cid}/classroom`),
    api("/api/videos"),
  ]);
  const tabs = [["notice", "通知公告", "📢"], ["study", "在线学习", "▤"], ["checkin", "在线签到", "✓"],
    ["work", "图文作业", "▣"], ["code", "编程作业", "▢"], ["exam", "在线考试", "◈"],
    ["material", "教学资料", "▥"], ["discuss", "互动讨论", "☰"], ["groups", "课堂分班", "◍"],
    ["data", "数据总览", "◔"]];
  const cur = S.classroomTab || "notice";
  const placeholder = (label) => `
    <div class="card" style="padding:26px;text-align:center">
      <b>${label}</b>
      <p class="small muted" style="margin:8px 0 0">该模块为课堂扩展功能，先按学习通栏目预留，后续版本开放。</p>
    </div>`;
  const notice = d.announcements.map((a) => `
    <div class="card" style="margin-bottom:12px">
      <div class="row" style="gap:8px;align-items:center">
        <span class="tag red">${esc(a.scope)}</span><b style="font-size:15px">${esc(a.title)}</b>
      </div>
      <div class="tiny muted" style="margin-top:6px">${esc(a.teacher)} · ${esc(a.created_at)}</div>
      <div class="small" style="margin-top:10px;white-space:pre-wrap;line-height:1.8">${esc(a.content)}</div>
    </div>`).join("") || '<div class="empty">暂无通知</div>';
  const lessons = d.lessons.map((l) => `
    <div class="between" style="padding:9px 0;border-bottom:1px solid #f2f2f2">
      <div><b class="small">${esc(l.title)}</b>
        <div class="tiny muted">${esc(l.chapter)} · ${l.duration_min} 分钟</div></div>
      <a class="btn sm" href="#/lesson/${l.id}">进入</a>
    </div>`).join("") || '<div class="empty">课程还没有课时</div>';
  const materials = vids.items.map((v) => `
    <div class="between" style="padding:9px 0;border-bottom:1px solid #f2f2f2">
      <div><b class="small">${esc(v.title)}</b>
        <div class="tiny muted">${esc(v.teacher)}${v.description ? " · " + esc(v.description) : ""}</div></div>
      <a class="btn sm" href="${esc(v.url)}" target="_blank">打开视频</a>
    </div>`).join("") || '<div class="empty">老师还没有发布视频</div>';
  const sess = d.checkin.session;
  const modeLabel = { click: "点击签到", qrcode: "二维码签到", location: "位置签到" };
  const checkin = `
    <div class="card" style="padding:20px">
      <div class="between"><div><b style="font-size:16px">今日签到</b>
        <div class="tiny muted" style="margin-top:4px">${esc(d.checkin.day)} · 已签到 ${d.checkin.count_today} 人${sess ? " · " + (modeLabel[sess.mode] || "签到") + " · 剩 " + sess.remaining + " 分钟" : ""}</div></div>
        ${d.checkin.done
          ? `<span class="tag green">已签到 ${esc(d.checkin.time)}</span>`
          : sess && sess.mode === "qrcode"
            ? `<span class="row" style="gap:6px"><input class="input" id="cr-code" placeholder="输入签到码" style="width:110px"><button class="btn solid" id="cr-checkin">签到</button></span>`
            : `<button class="btn solid" id="cr-checkin">立即签到</button>`}
      </div>
      ${sess ? `<div class="small muted" style="margin-top:12px;line-height:1.8">
        ${sess.mode === "qrcode" ? "老师发起了二维码签到，请输入签到码完成签到。" : ""}
        ${sess.mode === "location" ? `老师发起了位置签到${sess.location ? "，地点：" + esc(sess.location) : ""}，到现场后点立即签到。` : ""}
        ${sess.mode === "click" ? "老师发起了限时签到，请在剩余时间内完成。" : ""}
        截止 ${esc(sess.close_at)}。</div>` : `<div class="small muted" style="margin-top:14px;line-height:1.8">
        签到用于课堂出勤统计。每人每门课每天一次，重复签到不会重复计数。</div>`}
    </div>`;
  const body = cur === "notice" ? notice
    : cur === "study" ? `<div class="card" style="padding:16px">${lessons}</div>`
      : cur === "checkin" ? checkin
        : cur === "material" ? `<div class="card" style="padding:16px">${materials}</div>`
          : placeholder(tabs.find((x) => x[0] === cur)?.[1] || "");
  layout("", `
    <div class="tiny muted" style="margin-bottom:8px"><a href="#/course/${cid}">${esc(d.course.title)}</a> / 课堂</div>
    <div class="section-head" style="margin-top:0"><div><h2 style="font-size:20px">课堂</h2>
      <p>${esc(d.course.title)} · ${d.course.hours} 学时 · 通知、学习与签到都在这里</p></div>
      <a class="btn" href="#/course/${cid}">返回课程</a></div>
    <div class="classroom-layout">
      <aside class="classroom-side">
        ${tabs.map(([k, label, icon]) => `
          <button class="side-item ${cur === k ? "on" : ""}" data-crtab="${k}">
            <span class="ic">${icon}</span>${label}</button>`).join("")}
      </aside>
      <section id="cr-body">${body}</section>
    </div>`);
  $$("[data-crtab]").forEach((b) => b.onclick = () => { S.classroomTab = b.dataset.crtab; render(); });
  const ck = $("#cr-checkin");
  if (ck) ck.onclick = async () => {
    try {
      const codeEl = $("#cr-code");
      const code = codeEl ? codeEl.value.trim() : "";
      const q = code ? `?code=${encodeURIComponent(code)}` : "";
      const r = await api(`/api/courses/${cid}/checkin${q}`, { method: "POST" });
      toast(r.already ? "今天已经签到过了" : "签到成功");
      render();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------------- 作业提交页（学习通式） ---------------- */
async function viewAssignment(taskId) {
  const d = await api("/api/messages/tasks/" + taskId);
  const t = d.task, sub = d.submission, sb = d.sandbox;
  const due = t.due_date ? `截止 ${t.due_date}` : "无截止日期";
  layout("", `
    <div class="page-head"><div>
      <a class="small" href="#/workbench">← 返回个人中心</a>
      <h1 style="margin-top:4px">${esc(t.title)}</h1>
      <p>${esc(t.teacher)} · ${due}${t.points ? " · " + t.points + " 积分" : ""}${sb ? " · 编程作业" : ""}</p></div>
      <span class="tag ${sub ? "green" : "red"}">${sub ? "已提交" : "待提交"}</span></div>
    <div class="grid" style="grid-template-columns:1fr 320px;align-items:start">
      <div class="card" style="padding:16px">
        <b>任务要求</b>
        <p class="small" style="margin:8px 0 0;white-space:pre-wrap;line-height:1.7">${esc(t.description || "老师没有填写额外要求，按要求完成并提交即可。")}</p>
        ${t.kind === "hardware" ? `<div class="card tight" style="margin-top:14px;background:#fafafa">
          <div class="between"><b class="small">工程作业 · 硬件电路与 C 程序</b>
            <span class="tag red">AI 检测</span></div>
          <p class="small muted" style="margin:6px 0 8px">上传电路图、EDA 源文件、网表、程序包与说明，AI 检测后提交给老师。</p>
          <a class="btn solid" href="#/hardware?task=${taskId}&title=${encodeURIComponent(t.title)}">进入工程材料提交</a>
        </div>` : ""}
        ${sb ? `<div class="card tight" style="margin-top:14px;background:#fafafa">
          <div class="between"><b class="small">沙盒环境 · ${esc(sb.title)}</b>
            <span class="tiny muted">${esc(sb.lang)}</span></div>
          <p class="small muted" style="margin:6px 0 10px;white-space:pre-wrap">${esc(sb.desc)}</p>
          <textarea class="textarea" id="as-code" rows="14" style="min-height:300px;font-family:Consolas,Monaco,monospace;font-size:12.5px">${esc(sub && sub.code ? sub.code : sb.starter)}</textarea>
          <div class="row" style="gap:8px;margin-top:8px;align-items:center">
            <button class="btn sm" id="as-run">运行代码</button>
            <span class="tiny muted">Python 可在线运行；JavaScript 请到「练习-编程练习」运行。</span>
          </div>
          <pre id="as-out" class="tiny" style="display:none;margin-top:8px;background:#111;color:#0f0;padding:10px;border-radius:6px;max-height:180px;overflow:auto"></pre>
        </div>` : ""}
        <div class="card tight" style="margin-top:14px;background:#fafafa">
          <div class="between"><b class="small">我的提交</b>
            <span class="row" style="gap:8px">${sub && sub.score != null ? `<span class="tag green">评分 ${sub.score}</span>` : ""}<span class="tiny muted">${sub ? "提交于 " + esc(sub.created_at) : "还没有提交"}</span></span></div>
          <div style="margin-top:10px">
            <textarea class="textarea" id="as-content" rows="4" placeholder="填写作业说明 / 完成情况">${sub ? esc(sub.content) : ""}</textarea>
            <div class="row" style="gap:8px;margin-top:10px;align-items:center">
              <input type="file" id="as-file" class="input" accept="image/*,video/*,.pdf,.ppt,.pptx,.doc,.docx,.zip">
              <span class="tiny muted">${sub && sub.attachment_url ? `已上传：${esc(sub.attachment_name || "附件")}` : "支持图片、视频、文档"}</span>
            </div>
            ${sub && sub.attachment_url ? `<div style="margin-top:6px"><a class="tiny" href="${esc(sub.attachment_url)}" target="_blank">查看已提交附件</a> · <a class="tiny" href="${esc(sub.attachment_url)}" download="${esc(sub.attachment_name || '')}">下载附件</a></div>` : ""}
            ${sub && sub.comment ? `<div class="tiny muted" style="margin-top:6px">老师评语：${esc(sub.comment)}</div>` : ""}
            <div class="row" style="gap:8px;margin-top:12px">
              <button class="btn solid" id="as-submit">${sub ? "更新提交" : "提交作业"}</button>
              <button class="btn ghost" id="as-cancel">取消</button>
            </div>
          </div>
        </div>
      </div>
      <div class="card" style="padding:16px">
        <b>提交须知</b>
        <ul class="small muted" style="margin:8px 0 0;padding-left:18px;line-height:1.9">
          ${sb ? "<li>代码会随作业一起提交，老师可查看</li>" : ""}
          <li>支持图片、视频、文档，单个文件不超过 300MB</li>
          <li>提交后可在截止前重新提交覆盖</li>
          <li>老师会在班级管理里看到你的提交</li>
        </ul>
      </div>
    </div>`);
  $("#as-cancel").onclick = () => history.back();
  const runBtn = $("#as-run");
  if (runBtn) runBtn.onclick = async () => {
    const out = $("#as-out");
    out.style.display = "block";
    out.textContent = "运行中…";
    try {
      const r = await api("/api/sandbox/run", { method: "POST", body: {
        task_id: sb.id, code: $("#as-code").value } });
      const lines = (r.results || []).map((x, i) =>
        `${x.ok ? "✅" : "❌"} 用例 ${i + 1}：${x.got ? "输出 " + x.got : "无输出"}${x.error ? "\n" + x.error : ""}`);
      out.textContent = `通过 ${r.passed}/${r.total}\n` + lines.join("\n");
    } catch (e) { out.textContent = e.message; }
  };
  $("#as-submit").onclick = async () => {
    const content = $("#as-content").value.trim();
    const codeEl = $("#as-code");
    const code = codeEl ? codeEl.value : "";
    const f = $("#as-file").files[0];
    if (!content && !f && !code.trim() && !(sub && sub.attachment_url)) {
      toast("请填写说明、提交代码或选择文件", true);
      return;
    }
    try {
      let attachment_url = sub ? sub.attachment_url : "";
      let attachment_name = sub ? sub.attachment_name : "";
      if (f) {
        const fd = new FormData();
        fd.append("file", f);
        const r = await fetch("/api/uploads", { method: "POST", headers: { Authorization: "Bearer " + S.token }, body: fd });
        const j = await r.json();
        if (!r.ok) throw new Error(j.detail || "上传失败");
        attachment_url = j.url;
        attachment_name = f.name;
      }
      await api(`/api/messages/tasks/${taskId}/submit`, { method: "POST", body: {
        content, attachment_url, attachment_name,
        code, language: sb ? sb.lang : "" } });
      toast("作业已提交");
      render();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------------- 学习目标（gamified） ---------------- */
async function viewGoals() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后设定你的学习目标</h3>
      <p>先问目标，再给路径；有等级、连续天数与积分奖励</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const d = await api("/api/goals/overview");
  const g = d.gamify;
  const plan = d.plan;
  const maxWeek = Math.max(1, ...d.week.map((x) => x.minutes));
  const weekSum = d.week.reduce((a, x) => a + x.minutes, 0);
  const weekDays = d.week.filter((x) => x.minutes > 0).length;
  layout("profile", `
    <div class="between" style="margin-bottom:14px;flex-wrap:wrap;gap:10px">
      <div><h2 style="margin:0;font-size:22px">学习目标</h2>
        <p class="muted small" style="margin:4px 0 0">目标 → 路径 → 每次学习都有反馈；坚持比用力更重要</p></div>
      <div class="row">
        <button class="btn" id="gl-edit">修改目标</button>
        <a class="btn" href="#/chain">知识链路</a>
        <a class="btn" href="#/profile">能力档案</a>
        <button class="btn solid" id="gl-learn">继续学习</button>
      </div>
    </div>

    <div class="card" style="margin-bottom:16px;background:linear-gradient(135deg,#fff,#fff5f5)">
      <div class="between" style="flex-wrap:wrap;gap:12px">
        <div>
          <span class="tag red">目标：${esc(d.user.goal_label)}</span>
          <span class="tag line">每周 ${d.user.weekly_hours} 小时</span>
          ${plan ? `<span class="tag line">${plan.total_weeks} 周计划 · ${plan.completed}/${plan.steps} 门</span>` : ""}
          <div class="small" style="margin-top:8px">${plan ? "当前路径：" + esc(plan.title) : "还没有路径，点「修改目标」生成一条"}</div>
        </div>
        <div style="text-align:right">
          <b style="font-size:26px">${d.today.minutes}</b> <span class="muted">/ ${d.today.target} 分钟</span>
          <div class="tiny muted">今日学习目标</div>
        </div>
      </div>
      ${plan ? `<div class="bar" style="margin-top:12px"><i style="width:${plan.percent}%"></i></div>` : ""}
    </div>

    <div class="grid g4" style="margin-bottom:16px">
      <div class="stat"><b>🔥 ${g.streak}</b><span>连续学习天数（最长 ${g.best_streak}）</span></div>
      <div class="stat"><b>${g.points}</b><span>积分${g.checkin_points ? "（今日签到 +" + g.checkin_points + "）" : ""}</span></div>
      <div class="stat"><b>Lv.${g.level}</b><span>等级（${g.into}/${g.need} 到下一级）</span></div>
      <div class="stat"><b>${g.badges}</b><span>成就徽章</span></div>
    </div>

    <div class="grid" style="grid-template-columns:1fr 1fr;margin-bottom:16px">
      <div class="card" style="display:flex;flex-direction:column">
        <div class="between"><b>本周学习</b><span class="tiny muted">目标 ${d.weekly_target} 分钟</span></div>
        <div class="week-bars">
          ${d.week.map((x) => `
            <div class="wb" title="${x.date} · ${x.minutes} 分钟">
              <div class="wb-col"><i style="height:${Math.max(6, Math.round(x.minutes / maxWeek * 100))}%;background:${x.minutes ? "var(--red)" : "#e5e5e5"}"></i></div>
              <div class="tiny muted">${x.date.slice(5)}</div>
              <div class="tiny">${x.minutes}</div>
            </div>`).join("")}
        </div>
        <div class="week-sum">
          <span>本周合计 <b>${weekSum}</b> 分钟</span>
          <span class="tiny muted">日均 ${Math.round(weekSum / 7)} 分钟 · ${weekDays}/7 天有学习</span>
        </div>
      </div>
      <div class="card">
        <div class="between"><b>积分商城</b><span class="tiny muted">积分可以用来换权益</span></div>
        <div style="margin-top:10px">
          ${d.rewards.map((r) => `
            <div class="between" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div><b class="small">${esc(r.title)}</b>
                <div class="tiny muted">${esc(r.desc || "")}</div></div>
              <div class="row" style="gap:8px">
                <span class="tag ${r.affordable ? "red" : "line"}">${r.cost} 分</span>
                ${r.owned ? '<span class="tag green">已兑换</span>'
                  : `<button class="btn sm ${r.affordable ? "solid" : ""}" ${r.affordable ? "" : "disabled"} data-redeem="${r.id}">兑换</button>`}
              </div>
            </div>`).join("")}
        </div>
      </div>
    </div>

    <div class="grid" style="grid-template-columns:1fr 1fr">
      <div class="card">
        <div class="between"><b>积分明细</b><span class="tiny muted">每一分都有来源</span></div>
        <div style="margin-top:8px">
          ${d.logs.map((l) => `
            <div class="between small" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <span>${esc(l.reason)}<span class="tiny muted"> · ${esc(l.date)}</span></span>
              <span class="${l.amount >= 0 ? "plus" : "minus"}">${l.amount >= 0 ? "+" : ""}${l.amount}</span>
            </div>`).join("") || '<div class="small muted">还没有积分记录</div>'}
        </div>
      </div>
      <div class="card">
        <div class="between"><b>能力分布</b><a class="small" href="#/profile">完整档案 →</a></div>
        <div style="margin-top:10px">
          ${d.disciplines.map((x) => `
            <div class="disc-row ${x.discipline === d.user.primary ? "main" : "second"}">
              <span>${esc(x.discipline)}</span>
              <div class="b"><i style="width:${x.avg}%"></i></div>
              <b>${x.avg}</b>
            </div>`).join("")}
        </div>
      </div>
    </div>
  `);
  $("#gl-edit").onclick = goalOnboarding;
  $("#gl-learn").onclick = () => {
    location.hash = plan && plan.first_step ? "#/course/" + plan.first_step.ref_id : "#/courses";
  };
  $$("[data-redeem]").forEach((b) => b.onclick = async () => {
    try {
      const r = await api("/api/goals/redeem", { method: "POST", body: { reward_id: +b.dataset.redeem } });
      toast(`已兑换：${r.reward}，剩余 ${r.points} 积分`); render();
    } catch (e) { toast(e.message, true); }
  });
}


async function viewEvidence() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后提交证书 / 作品</h3>
      <button class="btn solid" id="tip-login">登录</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const [mine, comps, exp] = await Promise.all([
    api("/api/certificates/mine"), api("/api/competencies"), api("/api/profile/export"),
  ]);
  const statusTag = (s) => s === "approved" ? '<span class="tag green">已通过</span>'
    : s === "rejected" ? '<span class="tag line">未通过</span>'
      : '<span class="tag" style="background:#fff4e5;color:#b45309">待审核</span>';
  layout("", `
    <div class="section-head" style="margin-top:0"><div><h2>我的成果</h2>
      <p>证书、作品、报告都可以作为能力证明，教师审核后计入能力分</p></div>
      <div class="row" style="gap:8px">
        <a class="btn sm" href="#/profile">查看能力档案</a>
        <button class="btn sm solid" id="cv-open">＋ 提交证书 / 作品</button>
      </div></div>
    <div class="grid g2" style="align-items:start">
      <div class="card">
        <b>我的证书 / 作品</b>
        <div style="margin-top:10px">
          ${mine.items.map((c) => `
            <div style="padding:10px 0;border-bottom:1px solid #f2f2f2">
              <div class="between">
                <div><b class="small">${esc(c.title)}</b>
                  <div class="tiny muted">${esc(c.competency ? c.competency.code + " · " + c.competency.title : "")}
                    ｜ ${esc(c.kind_label)} ｜ +${c.weight} 分</div></div>
                <div>${statusTag(c.status)}</div>
              </div>
              ${c.url ? `<a class="tiny" href="${esc(c.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--red)">查看链接</a>` : ""}
              ${c.reviewer_note ? `<div class="tiny muted">审核意见：${esc(c.reviewer_note)}</div>` : ""}
            </div>`).join("") || '<div class="empty">还没有提交过证书 / 作品</div>'}
        </div>
      </div>
      <div class="card">
        <div class="between"><b>我的证书 / 作品</b><span class="tiny muted">${exp.evidences.length} 条</span></div>
        <div style="margin-top:8px">
          ${exp.evidences.map((e) => `
            <div class="between small" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <span>${esc(e.competency)} <span class="muted">· ${esc(e.source)}</span></span>
              <span class="tag red">+${e.weight}</span>
            </div>`).join("") || '<div class="empty">暂无记录</div>'}
        </div>
      </div>
    </div>
  `);
  $("#cv-open").onclick = () => evidenceModal(comps);
}

function evidenceModal(comps) {
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:18px">提交证书 / 作品</b>
        <button class="btn sm ghost" data-close>取消</button>
      </div>
      <div class="col" style="display:flex;flex-direction:column;gap:8px">
        <select class="select" id="cv-comp">
          ${comps.items.map((i) => `<option value="${esc(i.code)}">${esc(i.code)} ${esc(i.title)}</option>`).join("")}
        </select>
        <input class="input" id="cv-title" placeholder="标题，如：HCIA 证书 / 迁移项目仓库">
        <input class="input" id="cv-url" placeholder="链接（https://...，可选）">
        <div class="grid g2" style="gap:8px">
          <select class="select" id="cv-kind">
            <option value="cert">证书</option><option value="project">作品</option><option value="paper">报告</option>
          </select>
          <input class="input" id="cv-weight" type="number" value="15" min="5" max="30" placeholder="分值 5-30">
        </div>
        <textarea class="textarea" id="cv-note" placeholder="一句话说明（可选）"></textarea>
        <button class="btn solid" id="cv-submit">提交审核</button>
        <div class="tiny muted">审核通过后按分值计入对应能力；同一份材料只算一次。</div>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $$("[data-close]", mask).forEach((b) => b.onclick = close);
  $("#cv-submit", mask).onclick = async () => {
    try {
      await api("/api/certificates", { method: "POST", body: {
        competency_code: $("#cv-comp", mask).value,
        title: $("#cv-title", mask).value.trim(),
        url: $("#cv-url", mask).value.trim(),
        kind: $("#cv-kind", mask).value,
        weight: +$("#cv-weight", mask).value || 15,
        note: $("#cv-note", mask).value.trim() } });
      close();
      toast("已提交，等待教师审核");
      render();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------------- 能力档案（可打印） ---------------- */
async function viewProfile() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后生成能力档案</h3>
      <button class="btn solid" id="tip-login">登录</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const [exp, cmp] = await Promise.all([api("/api/profile/export"), api("/api/compare")]);
  const u = exp.user;
  const sec = (u.secondary || "").split(",").filter(Boolean);
  const strong = exp.competencies.filter((c) => c.score >= 70);
  const mid = exp.competencies.filter((c) => c.score >= 40 && c.score < 70);
  layout("profile", `
    <div class="between no-print" style="margin-bottom:14px">
      <div><h2 style="margin:0;font-size:22px">学习档案</h2>
        <p class="muted small" style="margin:4px 0 0">用于求职/答辩：能力证据、岗位方向与岗位匹配一页讲清</p></div>
      <div class="row">
        <button class="btn" id="pf-setup">修改起点/方向</button>
        <button class="btn solid" id="pf-print">打印 / 导出 PDF</button>
      </div>
    </div>
    <div class="profile-doc" id="profile-doc">
      <h1>${esc(u.name)} · 能力档案</h1>
      <div class="meta">${esc(u.school || "")} ${esc(u.major || "")} ｜
        起点：${u.level === "beginner" ? "零基础" : u.level === "foundation" ? "有基础" : "有项目经验"} ｜
        主学科：${esc(u.primary || "未设置")}${sec.length ? " ｜ 辅学科：" + sec.map(esc).join(" / ") : ""}</div>

      <h2>能力分布</h2>
      <table><thead><tr><th>学科</th><th>平均分</th><th>熟练项</th><th>覆盖率</th></tr></thead><tbody>
        ${exp.disciplines.map((x) => `<tr><td>${esc(x.discipline)}</td><td>${x.avg}</td>
          <td>${x.strong}</td><td>${x.coverage}%</td></tr>`).join("")}
      </tbody></table>

      <h2>能力明细（26 项）</h2>
      <table><thead><tr><th>能力项</th><th>学科</th><th>分数</th></tr></thead><tbody>
        ${exp.competencies.map((c) => `<tr><td>${esc(c.title)}</td>
          <td>${esc(c.discipline)}</td><td>${c.score}</td></tr>`).join("")}
      </tbody></table>

      <h2>已达成岗位目标</h2>
      ${exp.milestones.length ? `<table><thead><tr><th>岗位方向</th><th>达成时间</th></tr></thead><tbody>
        ${exp.badges.map((b) => `<tr><td>${esc(b.title)}</td><td>${esc(b.issued_at)}</td></tr>`).join("")}
      </tbody></table>` : '<p class="small muted">暂未达成，可在岗位方向页生成达标路径。</p>'}

      <h2>完成课程</h2>
      <p class="small">${exp.courses.map((c) => esc(c.title)).join("、") || "暂无"}</p>

      <h2>证据摘要（${exp.evidences.length} 条）</h2>
      <table><thead><tr><th>能力项</th><th>来源</th><th>分值</th></tr></thead><tbody>
        ${exp.evidences.slice(0, 15).map((e) => `<tr><td>${esc(e.competency)}</td>
          <td>${esc(e.source)}</td><td>+${e.weight}</td></tr>`).join("")}
      </tbody></table>

      <h2>与同届对比</h2>
      <table><thead><tr><th>学科</th><th>我</th><th>同届均值</th></tr></thead><tbody>
        ${cmp.disciplines.map((x) => `<tr><td>${esc(x.discipline)}</td><td>${x.mine}</td>
          <td>${x.cohort}</td></tr>`).join("")}
      </tbody></table>

      <p class="tiny muted" style="margin-top:18px">由鲲鹏创新人才培养平台生成 · ${new Date().toLocaleDateString("zh-CN")}</p>
    </div>
  `);
  $("#pf-print").onclick = () => window.print();
  $("#pf-setup").onclick = profileSetup;
}


window.addEventListener("hashchange", async () => {
  await render();
  const panel = $("#agent-panel");
  if (panel && panel.classList.contains("open")) {
    try { agentLoadContext(); agentFetchInsight(true); } catch (e) {}
  }
});
(async function boot() {
  $("#app").innerHTML = '<div class="empty" style="padding-top:80px">加载中…</div>';
  if (!location.hash) location.hash = "#/home";
  else await render();
})();


/* ---------------- 代码沙盒 ---------------- */
async function viewSandbox(taskId) {
  if (!S.user) {
    layout("practice", `<div class="login-tip"><h3>登录后使用编程练习</h3>
      <p>任务会写入你的能力证据，需要登录</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const d = await api("/api/sandbox/tasks");

  /* ---------- 任务选择页 ---------- */
  if (!taskId) {
    const lang = S.sbLang || "all";
    const items = d.items.filter((x) => lang === "all" || x.lang === lang);
    layout("practice", `
      <div class="section-head" style="margin-top:0"><div>
        <h2>编程练习</h2>
        <p>先选一个任务，再进入编辑器；提交后自动写入能力证据</p></div>
        <div class="col" style="align-items:flex-end;gap:8px">${practiceTabs("sandbox")}
          </div></div>
      <div class="row" style="gap:8px;margin-bottom:14px;flex-wrap:wrap">
        ${[["all", "全部"], ["js", "JavaScript"], ["python", "Python"], ["java", "Java"], ["c", "C"], ["cpp", "C++"]]
          .map(([k, label]) => `<button class="btn sm ${lang === k ? "solid" : ""}" data-lang="${k}">${label}</button>`).join("")}
        <span class="tiny muted" style="align-self:center">当前可运行：JavaScript、Python；Java / C / C++ 需容器环境</span>
      </div>
      <div class="sb-cards">
        ${items.map((x) => `
          <a class="sb-card" href="#/sandbox/${x.id}">
            <div class="between"><b>${esc(x.title)}</b><span class="tag ${x.lang === "python" ? "green" : "red"}">${x.lang.toUpperCase()}</span></div>
            <div class="tiny muted" style="margin:4px 0 8px">${esc(x.level)} · 通过率计入能力证据</div>
            <div class="small" style="color:var(--ink-2);min-height:44px">${esc(x.desc)}</div>
            <div class="sb-go">开始做题 →</div>
          </a>`).join("") || '<div class="empty">这个语言还没有任务</div>'}
      </div>`);
    $$("[data-lang]").forEach((b) => b.onclick = () => { S.sbLang = b.dataset.lang; render(); });
    return;
  }

  /* ---------- 编辑器页 ---------- */
  const t = await api("/api/sandbox/tasks/" + taskId);
  S.sandboxTask = t.id;
  S.sbResult = null;
  const hint = "运行后 AI 会在右下角弹出分析；代码或输出变多，面板会自动变高";
  layout("practice", `
    <div class="sb-head">
      <a class="small muted" href="#/sandbox">← 换一个任务</a>
      <div class="between" style="margin-top:6px">
        <div><h2 style="margin:0">${esc(t.title)}</h2>
          <div class="tiny muted" style="margin-top:2px">${esc(t.level)} · ${t.lang.toUpperCase()} · ${esc(hint)}</div></div>
        <span class="tag red">${t.lang.toUpperCase()}</span>
      </div>
    </div>
    <div class="card sb-editor-card">
      <p class="small muted" style="margin:0 0 10px">${esc(t.desc)}</p>
      <textarea class="agent-textarea" id="sb-code" rows="16" spellcheck="false"
        style="font-family:Consolas,Menlo,monospace;font-size:13px;line-height:1.65;width:100%;min-height:340px">${esc(t.starter)}</textarea>
      <div class="row" style="gap:10px;margin-top:10px">
        <button class="btn solid" id="sb-run">▶ 运行测试</button>
        <span class="small muted" id="sb-result">用例执行后这里显示通过情况</span>
      </div>
      <div class="row" style="justify-content:space-between;margin-top:12px">
        <span class="tiny muted">通过 ≥60% 自动写入能力证据</span>
        <div class="row" style="gap:8px">
          <button class="btn" id="sb-ai-open">💡 问 AI（检查 / 答案）</button>
          <button class="btn solid" id="sb-submit" disabled>提交</button>
        </div>
      </div>
    </div>`);

  const showResult = (res) => {
    S.sbResult = { passed: res.passed, total: res.total };
    $("#sb-result").innerHTML = res.results.map((x, i) =>
      `<span class="tag ${x.ok ? "green" : "red"}">用例 ${i + 1} ${x.ok ? "通过" : "失败"}</span>`).join(" ")
      + `<b style="margin-left:6px">${res.passed}/${res.total}</b>`;
    $("#sb-submit").disabled = res.passed === 0;
  };

  const sbAgent = async (mode) => {
    ensureAgent();
    const panel = $("#agent-panel");
    if (!panel) return;
    panel.classList.add("open", "sandbox-mode");
    const box = $("#agent-insight");
    $("#agent-ctx").textContent = "编程练习 · " + t.title;
    box.style.display = "block";
    box.innerHTML = `<div class="ai-ins-head">${mode === "answer" ? "参考答案" : "代码分析"}</div>
      <div class="tiny muted">AI 正在读你的代码…</div>`;
    try {
      const res = S.sbResult || { passed: 0, total: t.tests.length };
      const r = await api("/api/sandbox/ai", { method: "POST", body: {
        task_id: t.id, code: $("#sb-code") ? $("#sb-code").value : "", mode,
        passed: res.passed, total: res.total } });
      if (r.mode === "answer") {
        box.innerHTML = `<div class="ai-ins-head">参考答案</div>
          <pre class="sb-code-pre">${esc(r.answer)}</pre>
          <p class="small" style="margin:8px 0 4px">${esc(r.explain)}</p>
          <div class="tiny muted">${esc(r.note)}</div>
          <div class="row" style="gap:8px;margin-top:10px">
            <button class="btn sm" id="sb-ai-guide">🧭 还是引导我</button>
            <a class="btn sm ghost" href="#/sandbox">换个任务</a>
          </div>`;
      } else {
        box.innerHTML = `<div class="ai-ins-head">代码检查与思路</div>
          ${(r.issues || []).length ? `<div class="ai-sec">发现的问题</div><ul class="ai-ins-list">${r.issues.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
          <div class="ai-sec">思路与修改建议</div>
          <ol class="ai-ins-list">${r.hints.map((h) => `<li>${esc(h)}</li>`).join("")}</ol>
          ${r.advice ? `<div class="tiny muted" style="margin-top:6px">${esc(r.advice)}</div>` : ""}
          <div class="tiny muted" style="margin-top:6px">${esc(r.note || "")}</div>
          <div class="row" style="gap:8px;margin-top:10px">
            <button class="btn sm solid" id="sb-ai-answer">📖 直接看答案</button>
            <button class="btn sm ghost" id="sb-ai-close">继续改代码</button>
          </div>`;
      }
      const g = $("#sb-ai-guide"); if (g) g.onclick = () => sbAgent("guide");
      const a = $("#sb-ai-answer"); if (a) a.onclick = () => sbAgent("answer");
      const c = $("#sb-ai-close"); if (c) c.onclick = () => panel.classList.remove("open");
    } catch (e) {
      box.innerHTML = `<div class="ai-ins-head">代码检查与思路</div>
          ${(r.issues || []).length ? `<div class="ai-sec">发现的问题</div><ul class="ai-ins-list">${r.issues.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
          <div class="ai-sec">思路与修改建议</div><div class="small">${esc(e.message)}</div>`;
    }
  };

  const run = async () => {
    const code = $("#sb-code").value;
    if (t.lang !== "js") {
      try {
        $("#sb-result").textContent = "运行中…";
        const r = await api("/api/sandbox/run", { method: "POST", body: { task_id: t.id, code } });
        showResult(r);
        sbAgent("guide");
      } catch (e) { $("#sb-result").textContent = e.message; }
      return;
    }
    const src = `self.onmessage = (e) => {
      const { code, tests, fn } = e.data;
      let f;
      try { f = new Function(code + "\\nreturn " + fn + ";")(); }
      catch (err) { self.postMessage({ fatal: String(err) }); return; }
      const results = tests.map((x) => {
        try { const out = f.apply(null, x.args); return { ok: JSON.stringify(out) === JSON.stringify(x.expect) }; }
        catch (err) { return { ok: false, error: String(err) }; }
      });
      self.postMessage({ results });
    };`;
    const w = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
    const timer = setTimeout(() => { w.terminate(); $("#sb-result").textContent = "超时（3 秒）"; }, 3000);
    w.onmessage = (e) => {
      clearTimeout(timer);
      const r = e.data || {};
      if (r.fatal) { $("#sb-result").textContent = "代码错误：" + r.fatal; return; }
      const passed = r.results.filter((x) => x.ok).length;
      showResult({ passed, total: r.results.length, results: r.results });
      sbAgent(passed === r.results.length ? "answer" : "guide");
      w.terminate();
    };
    w.postMessage({ code, tests: t.tests, fn: t.fn });
  };
  $("#sb-run").onclick = run;
    agentSetChips("sandbox", [
    { label: "🔍 检查代码并讲思路", run: () => sbAgent("guide") },
    { label: "📖 直接给答案", run: () => sbAgent("answer") },
  ], "编程练习 · 已读取当前任务");
  $("#sb-ai-open").onclick = () => {
    ensureAgent();
    const p = $("#agent-panel");
    if (!p) return;
    p.classList.add("open", "sandbox-mode");
    agentLoadContext();
    sbAgent("guide");
  };
$("#sb-submit").onclick = async () => {
    try {
      const res = S.sbResult || { passed: 0, total: t.tests.length };
      const r = await api("/api/sandbox/submit", { method: "POST", body: {
        task_id: t.id, code: $("#sb-code").value, passed: res.passed, total: res.total } });
      toast(`已提交：${r.passed}/${r.total}（${r.score} 分）` + (r.evidence_created ? "，已写入能力证据" : ""));
    } catch (e) { toast(e.message, true); }
  };
}
/* ---------------- AI 面试：开场须知 / 摄像头 / 录制 ---------------- */
function ivStartRec() {
  if (!S.ivStream || typeof MediaRecorder === "undefined") return;
  const chunks = []; S.ivChunks = chunks;
  try {
    const rec = new MediaRecorder(S.ivStream);
    rec.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
    rec.onstop = () => { try { S.ivVideo = URL.createObjectURL(new Blob(chunks, { type: "video/webm" })); } catch (e) {} };
    rec.start(); S.ivRec = rec;
  } catch (e) {}
}
async function ivStartScreen() {
  S.ivScreenOn = false;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) return;
  try {
    const st = await navigator.mediaDevices.getDisplayMedia({
      video: { frameRate: 10 }, audio: false });
    S.ivScreenStream = st;
    const chunks = [];
    S.ivScreenChunks = chunks;
    const rec = new MediaRecorder(st, {
      mimeType: MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
        ? "video/webm;codecs=vp9" : "video/webm" });
    rec.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
    rec.onstop = () => {
      try { S.ivScreenVideo = URL.createObjectURL(new Blob(chunks, { type: "video/webm" })); } catch (e) {}
    };
    rec.start();
    S.ivScreenRec = rec;
    S.ivScreenOn = true;
    st.getVideoTracks()[0].onended = () => { S.ivScreenOn = false; };
  } catch (e) { S.ivScreenOn = false; }
}

function ivStopAll() {
  if (S.ivRec && S.ivRec.state !== "inactive") { try { S.ivRec.stop(); } catch (e) {} }
  S.ivRec = null;
  if (S.ivStream) { S.ivStream.getTracks().forEach((t) => t.stop()); S.ivStream = null; }
  if (S.ivScreenRec && S.ivScreenRec.state !== "inactive") { try { S.ivScreenRec.stop(); } catch (e) {} }
  S.ivScreenRec = null;
  if (S.ivScreenStream) { S.ivScreenStream.getTracks().forEach((t) => t.stop()); S.ivScreenStream = null; }
}
function ivNotice(jobId, direction, inviteToken) {
  $$(".modal-mask").forEach((m) => m.remove());
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:8px">
        <b style="font-size:18px">面试前须知</b>
        <button class="btn sm ghost" data-close>取消</button>
      </div>
      <ul class="iv-rules">
        <li>请确保<b>摄像头和麦克风</b>可用，环境安静、光线充足、网络稳定</li>
        <li>点击开始后会请求<b>摄像头</b>与<b>屏幕共享</b>权限，整场录制（仅保存在本机，不上传服务器）</li>
<li>编程沙盒 / 项目演示时，屏幕共享用于记录操作过程，保障面试公平</li>
        <li>面试期间<b>请勿切换页面或离开镜头</b>，切换会被记录，结束时展示次数</li>
        <li>预计 10–15 分钟；中途退出不会保存记录</li>
      </ul>
      <label class="chk" style="margin:10px 0;display:inline-flex">
        <input type="checkbox" id="iv-consent"> 我已阅读并同意，开始后不切换页面
      </label>
      <div id="iv-notice-err" class="small" style="color:var(--red);min-height:18px"></div>
      <div class="row" style="justify-content:flex-end;margin-top:8px">
        <button class="btn ghost" data-close>取消</button>
        <button class="btn solid" id="iv-go" disabled>请阅读（5）</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $$("[data-close]", mask).forEach((b) => b.onclick = close);
  const go = $("#iv-go", mask), chk = $("#iv-consent", mask);
  let left = 5;
  const sync = () => { go.disabled = !(left <= 0 && chk.checked); };
  const timer = setInterval(() => {
    left -= 1;
    if (left > 0) { go.textContent = "请阅读（" + left + "）"; }
    else { clearInterval(timer); go.textContent = "开始面试"; sync(); }
  }, 1000);
  chk.onchange = sync;
  go.onclick = async () => {
    go.disabled = true; go.textContent = "正在开启摄像头…";
    let stream = null;
    try { stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true }); }
    catch (err) {
      $("#iv-notice-err", mask).textContent = "摄像头/麦克风被拒绝：" + err.message + "。请允许权限后重试。";
      go.disabled = false; go.textContent = "重试开启"; return;
    }
    S.ivStream = stream; S.ivLeave = 0; S.ivVideo = null; S.ivStopped = false; S.ivLeaving = false;
    ivStartRec();
    go.textContent = "请允许屏幕共享（保障公平）…";
    await ivStartScreen();
    try {
      const st = inviteToken
        ? await api(`/api/interview/invite/${inviteToken}/start`, { method: "POST" })
        : await api("/api/interview/start", { method: "POST", body: { job_id: jobId, direction: direction || "" } });
      S.iv = { state: st, t0: Date.now() };
      close(); render();
    } catch (e) {
      ivStopAll(); $("#iv-notice-err", mask).textContent = e.message;
      go.disabled = false; go.textContent = "重试";
    }
  };
}









/* ---------------- 沙盒中心（搜索 + 分类） ---------------- */
async function viewLabs() {
  const items = [
    { id: "lab-net", title: "网络工程实验（eNSP / Packet Tracer）", cat: "网络", desc: "搭拓扑 + 配 VLAN/路由 + ping 验证，上传 .topo/.pkt 工程与录屏", href: "#/labtasks/network", tag: "真实工具", keys: "网络 ensp packet tracer topo pkt vlan 路由" },
    { id: "lab-corg", title: "计组实验（DS-VLAB / Logisim）", cat: "计组", desc: "半加器/全加器/数据通路，上传 .circ 工程与仿真截图", href: "#/labtasks/computer_org", tag: "真实工具", keys: "计组 dsvlab logisim circ 半加器 全加器" },
    { id: "lab-hw", title: "硬件实验（立创EDA / KiCad）", cat: "硬件", desc: "原理图 + 网表 + PCB，上传 .epro/.kicad_sch 工程与录屏", href: "#/labtasks/hardware", tag: "真实工具", keys: "硬件 电路 kicad 立创 eda 原理图 pcb" },
    
    { id: "sandbox", title: "编程练习（快速自测）", cat: "编程", desc: "JS/Python 在线运行，按用例判分", href: "#/sandbox", tag: "快速自测", keys: "编程 python js 算法 沙盒" },
    { id: "netsandbox", title: "网络实验（快速自测）", cat: "网络", desc: "填 IP/掩码/网关/VLAN/Trunk，规则校验", href: "#/netsandbox", tag: "快速自测", keys: "网络 vlan 路由 ip 子网 trunk" },
    { id: "corg", title: "计组实验（快速自测）", cat: "计组", desc: "逻辑门搭半加器，真值表验证", href: "#/corg", tag: "快速自测", keys: "计组 逻辑门 半加器 真值表" },
    { id: "hwlab", title: "硬件实验（快速自测）", cat: "硬件", desc: "智能小车选型检查", href: "#/hwlab", tag: "快速自测", keys: "硬件 选型 mcu 传感器 电源" },
    { id: "dsvlab", title: "DS-VLAB 计组虚拟实验室", cat: "计组", desc: "课程在线实验平台（外部）", href: "https://www.dsvlab.cn/vlab/vlab.html", tag: "外部", keys: "计组 电路 虚拟实验室 dsvlab" },
    { id: "circuitverse", title: "CircuitVerse 电路仿真", cat: "硬件", desc: "浏览器画逻辑电路并仿真（外部）", href: "https://circuitverse.org/", tag: "外部", keys: "硬件 电路 仿真 逻辑" },
    { id: "falstad", title: "Falstad 电路模拟", cat: "硬件", desc: "模拟/数字电路实时动画（外部）", href: "https://www.falstad.com/circuit/", tag: "外部", keys: "硬件 电路 模拟 仿真" },
    { id: "nandgame", title: "Nandgame 门电路闯关", cat: "计组", desc: "从 NAND 门搭到 CPU（外部）", href: "https://nandgame.com/", tag: "外部", keys: "计组 门电路 nand cpu" },
    { id: "pkt", title: "Packet Tracer / eNSP 下载", cat: "网络", desc: "本地网络模拟器安装入口", href: "https://www.netacad.com/courses/packet-tracer", tag: "外部", keys: "网络 packet tracer ensp pkt topo" },
  ];
  const cats = ["全部", "编程", "网络", "计组", "硬件"];
  layout("practice", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>实验中心</h2>
      <p>真实工具实验（上传工程 + 录屏 + 评审）和快速自测，一个页面搜索与分类</p></div>
      <div class="col" style="align-items:flex-end">${practiceTabs("labs")}</div>
    </div>
    <div class="card" style="padding:14px">
      <div class="row" style="gap:8px;align-items:center;flex-wrap:wrap">
        <input class="input" id="labs-q" placeholder="搜索沙盒 / 技术关键词，如 VLAN、半加器、KiCad" style="flex:1;min-width:240px">
        <button class="btn solid" id="labs-search">搜索</button>
      </div>
      <div class="row" style="gap:8px;margin-top:10px;flex-wrap:wrap" id="labs-cats">
        ${cats.map((c, i) => `<button class="btn sm ${i === 0 ? "solid" : ""}" data-cat="${c}">${c}</button>`).join("")}
        <span class="tiny muted" id="labs-count"></span>
      </div>
    </div>
    <div id="labs-grid" class="grid" style="grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px;margin-top:14px"></div>`);

  let cat = "全部";
  const paint = () => {
    const q = ($("#labs-q").value || "").trim().toLowerCase();
    const list = items.filter((x) => {
      const catOk = cat === "全部" || x.cat === cat;
      const okQ = !q || (x.title + x.desc + x.keys).toLowerCase().includes(q);
      return catOk && okQ;
    });
    $("#labs-count").textContent = `${list.length} / ${items.length} 个`;
    $("#labs-grid").innerHTML = list.map((x) => `
      <a class="card" href="${x.href}" ${x.tag === "外部" ? 'target="_blank" rel="noopener"' : ""}
         style="text-decoration:none;color:inherit;padding:14px;display:block">
        <div class="between"><b>${esc(x.title)}</b><span class="tag ${x.tag === "外部" ? "line" : "green"}">${esc(x.tag)}</span></div>
        <div class="small muted" style="margin-top:6px;line-height:1.6">${esc(x.desc)}</div>
        <div class="tiny muted" style="margin-top:8px">${esc(x.cat)}</div>
      </a>`).join("") || '<div class="empty">没有匹配的沙盒</div>';
  };
  $$("#labs-cats [data-cat]").forEach((b) => b.onclick = () => {
    cat = b.dataset.cat;
    $$("#labs-cats [data-cat]").forEach((x) => x.classList.toggle("solid", x === b));
    paint();
  });
  $("#labs-search").onclick = paint;
  $("#labs-q").onkeydown = (e) => { if (e.key === "Enter") paint(); };
  paint();
}



/* ---------------- 实验任务列表（真实工具） ---------------- */
async function viewLabTasks(category) {
  const cats = { network: "网络工程", computer_org: "计算机组成原理", hardware: "硬件设计" };
  const cat = cats[category] ? category : "network";
  const d = await api("/api/hardware/lab-tasks?category=" + cat);
  layout("practice", `
    <div class="section-head" style="margin-top:0"><div>
      <a class="small" href="#/labs">← 返回实验中心</a>
      <h2 style="margin-top:4px">${esc(cats[cat])} · 实验任务</h2>
      <p>选一个任务，按「任务需求 / 关键节点截图 / 上传格式」完成并提交，AI 按需求评分</p></div>
      <div class="col" style="align-items:flex-end">${practiceTabs("labs")}</div>
    </div>
    <div style="display:flex;flex-direction:column;gap:12px">
      ${(d.items || []).map((t) => `
        <div class="card" style="padding:16px">
          <div class="between"><b style="font-size:16px">${esc(t.title)}</b>
            <span class="tag ${t.recording_required ? "red" : "line"}">${t.recording_required ? "面试需录屏" : "截图即可"}</span></div>
          <div class="small muted" style="margin-top:6px;line-height:1.7">${esc(t.description)}</div>
          <div class="small" style="margin-top:8px"><b>任务需求（AI 按此评分）：</b>
            ${t.requirements.map((r) => `<span class="tag line" style="margin:2px 3px 2px 0">${esc(r.label)} ${r.points}</span>`).join("")}</div>
          <div class="tiny muted" style="margin-top:6px"><b>关键节点截图：</b>${t.checkpoints.join(" → ") || "无"}</div>
          <div class="tiny muted" style="margin-top:4px"><b>需上传格式：</b>${esc(t.formats)}</div>
          <div class="row" style="gap:8px;margin-top:10px">
            <a class="btn solid" href="#/hardware?cat=${cat}&lab=${t.id}&mode=practice">开始练习（只交截图）</a>
            <a class="btn" href="#/hardware?cat=${cat}&lab=${t.id}&mode=interview">面试模式（需录屏）</a>
          </div>
        </div>`).join("") || '<div class="empty">该方向还没有任务</div>'}
    </div>`);
}

/* ---------------- 计组沙盒：半加器门电路 ---------------- */
async function viewCorgSandbox() {
  layout("practice", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>计组实验</h2>
      <p>用逻辑门搭一个 1 位半加器：S = A XOR B，C = A AND B；选择门并验证真值表</p></div>
      <div class="col" style="align-items:flex-end">${practiceTabs("labs")}</div>
    </div>
    <div class="card" style="padding:16px">
      <div class="grid" style="grid-template-columns:1fr 1fr;gap:12px">
        <div><b class="small">Sum（S）用哪个门？</b>
          <select class="select" id="cg-s"><option value="">选择门</option><option>AND</option><option>OR</option><option>XOR</option><option>NOT</option></select></div>
        <div><b class="small">Carry（C）用哪个门？</b>
          <select class="select" id="cg-c"><option value="">选择门</option><option>AND</option><option>OR</option><option>XOR</option><option>NOT</option></select></div>
      </div>
      <div class="row" style="gap:8px;margin-top:12px">
        <button class="btn solid" id="cg-check">验证真值表</button>
        <button class="btn" id="cg-answer">参考答案</button>
      </div>
      <div id="cg-result" style="margin-top:10px"></div>
      <div class="tiny muted" style="margin-top:8px">真值表：00→S0 C0；01→S1 C0；10→S1 C0；11→S0 C1</div>
    </div>`);
  $("#cg-answer").onclick = () => { $("#cg-s").value = "XOR"; $("#cg-c").value = "AND"; };
  $("#cg-check").onclick = () => {
    const sGate = $("#cg-s").value, cGate = $("#cg-c").value;
    const rows = [["0", "0"], ["0", "1"], ["1", "0"], ["1", "1"]];
    const gate = (g, a, b) => g === "AND" ? (a && b) : g === "OR" ? (a || b) : g === "XOR" ? (a !== b) : !a;
    let ok = 0;
    const detail = rows.map(([a, b]) => {
      const A = a === "1", B = b === "1";
      const s = sGate ? gate(sGate, A, B) : false;
      const c = cGate ? gate(cGate, A, B) : false;
      const good = s === (A !== B) && c === (A && B);
      if (good) ok++;
      return `<div class="tiny ${good ? "" : "muted"}" style="color:${good ? "#1f9d55" : "#c7000b"}">${a}${b} → S=${s ? 1 : 0} C=${c ? 1 : 0} ${good ? "✓" : "✗ 期望 S=" + (A !== B ? 1 : 0) + " C=" + (A && B ? 1 : 0)}</div>`;
    }).join("");
    const score = Math.round(100 * ok / 4);
    $("#cg-result").innerHTML = `<div class="card tight" style="background:#fafafa">
      <div class="between"><b>验证结果</b><span class="tag ${score === 100 ? "green" : "red"}">${score} 分 · ${ok}/4 组通过</span></div>
      <div style="margin-top:6px">${detail}</div>
      ${score === 100 ? '<div class="tiny" style="margin-top:6px">半加器正确：异或负责和、与门负责进位。</div>' : '<div class="tiny muted" style="margin-top:6px">提示：和位用异或门，进位用与门。</div>'}
    </div>`;
  };
}

/* ---------------- 硬件沙盒：智能小车选型 ---------------- */
async function viewHwSandbox() {
  const parts = [
    ["mcu", "主控 MCU（如 STM32 / 鲲鹏边缘板）", true],
    ["driver", "电机驱动模块", true],
    ["sensor", "超声波/红外避障传感器", true],
    ["power", "电源与稳压模块", true],
    ["comm", "无线通信模块（Wi-Fi/蓝牙）", false],
    ["camera", "摄像头模块", false],
    ["oled", "OLED 显示屏", false],
  ];
  layout("practice", `
    <div class="section-head" style="margin-top:0"><div>
      <h2>硬件实验</h2>
      <p>给「智能避障小车」选型：勾选必要模块，系统检查方案是否完整、是否有多余成本</p></div>
      <div class="col" style="align-items:flex-end">${practiceTabs("labs")}</div>
    </div>
    <div class="card" style="padding:16px">
      <div style="display:flex;flex-direction:column;gap:6px">
        ${parts.map(([k, label]) => `<label class="chk"><input type="checkbox" class="hw-part" value="${k}" data-req="${label ? 1 : 0}"> ${esc(label)}</label>`).join("")}
      </div>
      <div class="row" style="gap:8px;margin-top:12px">
        <button class="btn solid" id="hw-check">验证方案</button>
        <button class="btn" id="hw-answer">参考答案</button>
      </div>
      <div id="hw-result" style="margin-top:10px"></div>
    </div>`);
  $("#hw-answer").onclick = () => {
    document.querySelectorAll(".hw-part").forEach((x) => { x.checked = ["mcu", "driver", "sensor", "power"].includes(x.value); });
  };
  $("#hw-check").onclick = () => {
    const picked = new Set([...document.querySelectorAll(".hw-part:checked")].map((x) => x.value));
    const required = ["mcu", "driver", "sensor", "power"];
    const missing = required.filter((x) => !picked.has(x));
    const extra = [...picked].filter((x) => !required.includes(x));
    const score = Math.max(0, 100 - missing.length * 20 - extra.length * 5);
    $("#hw-result").innerHTML = `<div class="card tight" style="background:#fafafa">
      <div class="between"><b>选型结果</b><span class="tag ${missing.length ? "red" : extra.length ? "line" : "green"}">${score} 分</span></div>
      <ul class="small" style="margin:6px 0 0 16px">
        ${missing.map((x) => `<li style="color:#c7000b">缺少必要模块：${({mcu:"主控 MCU",driver:"电机驱动",sensor:"避障传感器",power:"电源"})[x]}</li>`).join("") || "<li style='color:#1f9d55'>必要模块齐全</li>"}
        ${extra.map((x) => `<li class="muted">非必需：${x}（可以加，但会增加成本）</li>`).join("")}
      </ul>
      <div class="tiny muted" style="margin-top:6px">更完整的电路请在 DS-VLAB / CircuitVerse 绘制并上传工程文件；专业软件制作需全程录屏。</div>
    </div>`;
  };
}

/* ---------------- 网络工程沙盒 ---------------- */
async function viewNetSandbox() {
  layout("practice", `
    <div class="section-head" style="margin-top:0"><div><h2>网络工程沙盒</h2>
      <p>给 PC 和路由器配置 IP / 掩码 / 网关 / VLAN，点「验证配置」检查端到端连通</p></div></div>
    <div class="grid" style="grid-template-columns:1fr 1fr 1fr;gap:12px;align-items:start">
      <div class="card" style="padding:14px">
        <b>PC1</b>
        <div style="display:flex;flex-direction:column;gap:8px;margin-top:8px">
          <input class="input" id="ns-p1-ip" placeholder="IP，如 192.168.10.10">
          <input class="input" id="ns-p1-mask" placeholder="掩码，如 255.255.255.0">
          <input class="input" id="ns-p1-gw" placeholder="网关，如 192.168.10.1">
          <select class="select" id="ns-p1-vlan"><option value="10">VLAN 10</option><option value="20">VLAN 20</option></select>
        </div>
      </div>
      <div class="card" style="padding:14px">
        <b>PC2</b>
        <div style="display:flex;flex-direction:column;gap:8px;margin-top:8px">
          <input class="input" id="ns-p2-ip" placeholder="IP，如 192.168.20.10">
          <input class="input" id="ns-p2-mask" placeholder="掩码，如 255.255.255.0">
          <input class="input" id="ns-p2-gw" placeholder="网关，如 192.168.20.1">
          <select class="select" id="ns-p2-vlan"><option value="10">VLAN 10</option><option value="20">VLAN 20</option></select>
        </div>
      </div>
      <div class="card" style="padding:14px">
        <b>路由器 R1</b>
        <div style="display:flex;flex-direction:column;gap:8px;margin-top:8px">
          <input class="input" id="ns-r1-a" placeholder="G0/0 IP（PC1 网关）">
          <input class="input" id="ns-r1-b" placeholder="G0/1 IP（PC2 网关）">
          <input class="input" id="ns-trunk" placeholder="Trunk 允许 VLAN，如 10,20">
        </div>
      </div>
    </div>
    <div class="row" style="gap:8px;margin-top:12px">
      <button class="btn solid" id="ns-check">验证配置</button>
      <button class="btn" id="ns-answer">查看参考答案</button>
      <button class="btn ghost" id="ns-reset">重置</button>
    </div>
    <div id="ns-result" style="margin-top:12px"></div>`);

  const ipOk = (s) => /^(\d{1,3}\.){3}\d{1,3}$/.test((s || "").trim()) &&
    s.trim().split(".").every((n) => +n >= 0 && +n <= 255);
  const maskOk = (s) => ipOk(s) && ["255.255.255.0", "255.255.0.0", "255.255.255.128",
    "255.255.255.192", "255.255.255.224", "255.255.255.240"].includes(s.trim());
  const net = (ip, mask) => {
    const a = ip.trim().split(".").map(Number), m = mask.trim().split(".").map(Number);
    return a.map((x, i) => x & m[i]).join(".");
  };
  $("#ns-answer").onclick = () => {
    const v = { "ns-p1-ip": "192.168.10.10", "ns-p1-mask": "255.255.255.0", "ns-p1-gw": "192.168.10.1",
      "ns-p2-ip": "192.168.20.10", "ns-p2-mask": "255.255.255.0", "ns-p2-gw": "192.168.20.1",
      "ns-r1-a": "192.168.10.1", "ns-r1-b": "192.168.20.1", "ns-trunk": "10,20" };
    Object.entries(v).forEach(([id, val]) => { $("#" + id).value = val; });
    $("#ns-p1-vlan").value = "10"; $("#ns-p2-vlan").value = "20";
  };
  $("#ns-reset").onclick = () => {
    ["ns-p1-ip", "ns-p1-mask", "ns-p1-gw", "ns-p2-ip", "ns-p2-mask",
     "ns-p2-gw", "ns-r1-a", "ns-r1-b", "ns-trunk"].forEach((id) => { $("#" + id).value = ""; });
    $("#ns-result").innerHTML = "";
  };
  $("#ns-check").onclick = () => {
    const p1 = $("#ns-p1-ip").value, m1 = $("#ns-p1-mask").value, g1 = $("#ns-p1-gw").value;
    const p2 = $("#ns-p2-ip").value, m2 = $("#ns-p2-mask").value, g2 = $("#ns-p2-gw").value;
    const ra = $("#ns-r1-a").value, rb = $("#ns-r1-b").value;
    const trunk = ($("#ns-trunk").value || "").replace(/\s/g, "");
    const vlan1 = $("#ns-p1-vlan").value, vlan2 = $("#ns-p2-vlan").value;
    const checks = [];
    const add = (ok, text) => checks.push({ ok, text });
    add(ipOk(p1) && maskOk(m1), "PC1 的 IP / 掩码格式正确");
    add(ipOk(p2) && maskOk(m2), "PC2 的 IP / 掩码格式正确");
    const cross = ipOk(p1) && ipOk(p2) && maskOk(m1) && maskOk(m2) && net(p1, m1) !== net(p2, m2);
    add(cross, "PC1 与 PC2 处于不同网段（需要路由）");
    add(ipOk(g1) && ipOk(ra) && net(p1, m1) === net(ra, "255.255.255.0") && g1.trim() === ra.trim(),
      "PC1 网关指向 R1 的 G0/0，且同网段");
    add(ipOk(g2) && ipOk(rb) && net(p2, m2) === net(rb, "255.255.255.0") && g2.trim() === rb.trim(),
      "PC2 网关指向 R1 的 G0/1，且同网段");
    add(vlan1 === "10" && vlan2 === "20", "PC1 / PC2 分别规划在 VLAN 10 / VLAN 20");
    add(trunk.includes("10") && trunk.includes("20"), "Trunk 允许 VLAN 10 与 VLAN 20 通过");
    const passed = checks.filter((c) => c.ok).length;
    const score = Math.round(100 * passed / checks.length);
    $("#ns-result").innerHTML = `
      <div class="card tight" style="background:#fafafa">
        <div class="between"><b>验证结果</b>
          <span class="tag ${score >= 80 ? "green" : score >= 50 ? "line" : "red"}">${score} 分 · ${passed}/${checks.length} 项通过</span></div>
        <ul class="small" style="margin:8px 0 0 16px">
          ${checks.map((c) => `<li style="color:${c.ok ? "#1f9d55" : "#c7000b"}">${c.ok ? "✓" : "✗"} ${esc(c.text)}</li>`).join("")}
        </ul>
        <div class="tiny muted" style="margin-top:8px">提示：PC 跨网段访问时，源主机用网关 MAC 封装，路由器按目的网段转发；VLAN 与 Trunk 决定二层可达性。</div>
      </div>`;
  };
  $("#ns-answer").onclick();
}



/* 真实工具实验包：工具、任务、上传格式 */
const LAB_META = {
  network: {
    label: "网络工程实验", defaultTitle: "网络工程实验：企业网配置与连通验证",
    tools: [["eNSP（华为，本地）", "https://support.huawei.com/enterprise/zh/software/251663270-ESW"],
            ["Cisco Packet Tracer", "https://www.netacad.com/courses/packet-tracer"]],
    task: "用 eNSP / Packet Tracer 搭建拓扑：两台 PC + 交换机 + 路由器，配置 VLAN、Trunk、网关与静态路由，验证跨网段互通。",
    formats: "拓扑工程 .topo / .pkt / .pka / .gns3project；抓包 .pcapng；设备配置文本；拓扑截图 png/jpg",
    rec: "全程录屏：拓扑搭建 + 设备配置 + ping 验证过程",
  },
  computer_org: {
    label: "计组实验", defaultTitle: "计组实验：半加器/全加器与 CPU 数据通路",
    tools: [["DS-VLAB 在线实验室", "https://www.dsvlab.cn/vlab/vlab.html"],
            ["Logisim（本地）", "https://github.com/logisim-evolution/logisim-evolution"]],
    task: "在 DS-VLAB / Logisim 中完成半加器或全加器电路，导出电路文件并截图真值表/波形。",
    formats: "Logisim .circ；DS-VLAB 截图/报告 pdf；HDL .v/.sv/.vhd；实验报告 pdf",
    rec: "全程录屏：元件放置、连线、仿真验证过程",
  },
  hardware: {
    label: "硬件实验", defaultTitle: "硬件实验：原理图设计 + PCB",
    tools: [["立创EDA 专业版", "https://pro.lceda.cn/"], ["KiCad", "https://www.kicad.org/"],
            ["CircuitVerse 电路仿真", "https://circuitverse.org/"]],
    task: "设计一个完整电路（如智能小车驱动/电源），导出原理图、网表；可选 PCB 与 Gerber。",
    formats: "立创EDA .epro/.elibz；KiCad .kicad_sch/.kicad_pcb/.kicad_pro；Altium .SchDoc/.PcbDoc；网表 .net；Gerber zip；图片/PDF",
    rec: "全程录屏：软件界面 + 绘制/布线过程",
  },
  programming: {
    label: "编程实验", defaultTitle: "编程实验：项目代码与运行验证",
    tools: [["平台编程沙盒", "/#/sandbox"], ["Git 仓库（可选）", ""]],
    task: "完成指定编程任务，提交源码工程与运行结果；可附仓库链接。",
    formats: "源码 zip（.py/.js/.c/.java）；运行截图；仓库链接",
    rec: "全程录屏：编码 + 运行 + 调试过程",
  },
};

/* ---------------- 工程能力提交（硬件电路 + 代码） ---------------- */
async function viewHardware() {
  const qs = new URLSearchParams((location.hash.split("?")[1] || ""));
  const taskId = +qs.get("task") || 0;
  const projectId = +qs.get("project") || 0;
  let presetTitle = qs.get("title") || "";
  const cat = LAB_META[qs.get("cat")] ? qs.get("cat") : "hardware";
  const meta = LAB_META[cat];
  const labId = +qs.get("lab") || 0;
  const mode = qs.get("mode") === "interview" ? "interview" : "practice";
  let labTask = null;
  if (labId) {
    try { labTask = await api("/api/hardware/lab-tasks/" + labId); } catch (e) { labTask = null; }
  }
  if (!presetTitle) presetTitle = labTask ? labTask.title : meta.defaultTitle;
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后提交工程材料</h3>
      <p>上传电路图、EDA 文件、网表和程序包，AI 检测后给企业反馈</p>
      <button class="btn solid" id="hw-login">登录</button></div>`);
    $("#hw-login").onclick = () => needLogin();
    return;
  }
  let jobs = [];
  try { jobs = (await api("/api/jobs")).items || []; } catch (e) { jobs = []; }
  let mine = [];
  try { mine = (await api("/api/hardware/submissions/mine")).items || []; } catch (e) { mine = []; }
  layout("", `
    <div class="page-head"><div><h1>工程能力提交</h1>
      <p>第三步 · 硬件电路图与软件程序（C 语言）：上传后 AI 检测，企业可查看评分与反馈</p></div></div>
    ${taskId ? `<div class="card tight" style="margin-bottom:12px;background:#fff8f8">关联课程作业：提交后会自动回写作业提交。</div>` : ""}
    <div class="card tight" style="margin-bottom:12px;background:#fafafa">
      <div class="between"><b>${esc(labTask ? labTask.title : meta.label + " · 真实工具实验")}</b>
        <span class="tag ${mode === "interview" ? "red" : "line"}">${mode === "interview" ? "面试模式 · 需录屏 + 节点截图" : "练习模式 · 节点截图"}</span></div>
      <div class="small" style="margin-top:6px"><b>任务：</b>${esc(labTask ? labTask.description : meta.task)}</div>
      ${labTask ? `
        <div class="small" style="margin-top:6px"><b>AI 评分需求：</b>
          ${labTask.requirements.map((r) => `<span class="tag line" style="margin:2px 3px 2px 0">${esc(r.label)} ${r.points}</span>`).join("")}</div>
        <div class="small" style="margin-top:4px"><b>关键节点截图：</b>${labTask.checkpoints.map((x, i) => `<span class="tag green" style="margin:2px 3px 2px 0">${i + 1}. ${esc(x)}</span>`).join("") || "无"}</div>
        <div class="small" style="margin-top:4px"><b>需上传格式：</b>${esc(labTask.formats)}</div>` : ""}
      <div class="small" style="margin-top:4px"><b>工具：</b>${meta.tools.map(([n, u]) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a>` : esc(n)).join(" · ")}</div>
      <div class="small" style="margin-top:4px"><b>${mode === "interview" ? "面试要求：" : "练习要求："}</b>${mode === "interview" ? esc(meta.rec) + "；并上传关键节点截图" : "只需上传关键节点截图，可不录屏"}</div>
    </div>
    <div class="grid" style="grid-template-columns:1fr 360px;align-items:start">
      <div class="card" style="padding:16px;display:flex;flex-direction:column;gap:10px">
        <input class="input" id="hw-title" placeholder="提交标题，例如 智能小车电路与 C 程序" value="${esc(presetTitle || "智能小车电路与 C 程序")}" ${labTask ? "readonly" : ""}>
        ${labTask ? `<div class="tiny muted" style="padding:6px 0">方向：${esc(meta.label)}（已按实验任务锁定，不可更改）</div>` : `
        <select class="select" id="hw-cat">
          ${Object.entries(LAB_META).map(([k, v]) => `<option value="${k}" ${k === cat ? "selected" : ""}>${esc(v.label)}</option>`).join("")}
        </select>
        <select class="select" id="hw-job">
          <option value="">不关联岗位</option>
          ${jobs.map((j) => `<option value="${j.id}">${esc(j.title)} · ${esc(j.company || "")}</option>`).join("")}
        </select>`}
        ${[
          ["hw-image", "电路预览图", "image/*,.pdf", "png / jpg / pdf，页面展示用"],
          ["hw-eda", "EDA 源文件", ".zip,.sch,.brd,.dsn,.kicad_sch,.kicad_pcb,.kicad_pro,.kicad_sym,.schdoc,.pcbdoc,.epro,.elibz,.circ",
           "立创EDA .epro / KiCad / Altium .SchDoc+.PcbDoc / Eagle .sch+.brd / Logisim .circ（可 zip）"],
          ["hw-net", "网表文件", ".net,.txt,.zip,.cir,.sp", "从 EDA 导出的网表，AI 据此解析连接关系"],
          ["hw-prog", "程序 / 工程包", ".zip,.c,.h,.v,.sv,.vhd,.hex,.bit,.pkt,.pka,.topo,.gns3project,.pcap,.pcapng,.rar,.7z",
           "C/HDL/FPGA/网络拓扑工程包（zip 可解析，其余存档）"],
          ["hw-rec", "操作录屏", "video/*,.webm,.mp4", mode === "interview" ? "面试模式必须上传全程录屏" : "练习模式可不传（面试才要求）"],
        ].map(([id, label, accept, ph]) => `
          <div class="row" style="gap:8px;align-items:center">
            <span class="small" style="width:96px;color:var(--muted)">${label}</span>
            <label class="btn sm" style="cursor:pointer">上传文件
              <input type="file" id="${id}" accept="${accept}" hidden></label>
            <span class="tiny muted" id="${id}-name">${ph}</span>
          </div>`).join("")}
        ${labTask ? `<div class="card tight" style="background:#fafafa">
          <div class="between"><b class="small">关键节点截图（按顺序上传）</b><span class="tiny muted">${labTask.checkpoints.length} 个节点</span></div>
          ${labTask.checkpoints.map((cp, i) => `
            <div class="row" style="gap:8px;align-items:center;margin-top:8px">
              <span class="small" style="width:150px">${i + 1}. ${esc(cp)}</span>
              <label class="btn sm" style="cursor:pointer">上传截图
                <input type="file" id="hw-cp-${i}" accept="image/*" hidden></label>
              <span class="tiny muted" id="hw-cp-${i}-name">未选择</span>
            </div>`).join("")}
        </div>` : `<div class="row" style="gap:8px;align-items:center">
          <span class="small" style="width:96px;color:var(--muted)">关键节点截图</span>
          <label class="btn sm" style="cursor:pointer">上传截图
            <input type="file" id="hw-cps" accept="image/*" multiple hidden></label>
          <span class="tiny muted">可多选</span>
        </div>`}
        <input class="input" id="hw-software" placeholder="使用的专业软件，如 KiCad 8 / 立创EDA / Altium / Packet Tracer / DS-VLAB">
        <input class="input" id="hw-links" placeholder="文件/图片链接，多个用空格分隔（网盘、仓库、截图地址）">
        <textarea class="textarea" id="hw-desc" rows="4" placeholder="电路说明：说明电路组成、关键器件与连接关系"></textarea>
        <div class="tiny muted">专业软件制作请全程打开软件页面并录屏（AI 面试时开启屏幕共享），本页附工程文件与截图链接。</div>
        <details class="card tight" style="background:#fafafa">
          <summary class="small" style="cursor:pointer">支持上传的格式（不同技术方向）</summary>
          <ul class="tiny muted" style="margin:8px 0 0 16px;line-height:1.8">
            <li>电路图：png / jpg / pdf</li>
            <li>EDA 工程：立创EDA .epro / .elibz；KiCad .kicad_sch / .kicad_pcb / .kicad_pro（可 zip）；Altium .SchDoc / .PcbDoc；Eagle .sch / .brd；Logisim .circ</li>
            <li>网表：.net / .cir / .sp / .txt</li>
            <li>程序：.zip（含 .c/.h）或 .c/.h；HDL .v/.sv/.vhd；FPGA .xpr/.bit；固件 .hex</li>
            <li>网络：Packet Tracer .pkt/.pka；eNSP .topo（可 zip）；GNS3 .gns3project；抓包 .pcap/.pcapng</li>
            <li>结构/制造：.step/.stp/.stl；Gerber .gbr 或打包 zip</li>
          </ul>
        </details>
        <div class="row" style="gap:8px">
          <button class="btn solid" id="hw-save">提交 / 更新</button>
          <button class="btn" id="hw-check">AI 检测</button>
        </div>
        <div id="hw-result"></div>
      </div>
      <div class="card" style="padding:16px">
        <b>我的提交</b>
        <div style="margin-top:8px">
          ${mine.map((x) => `
            <div style="padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="small">${esc(x.title)}</b>
                <span class="tag ${x.score == null ? "line" : x.score >= 70 ? "green" : x.score >= 45 ? "line" : "red"}">${x.score == null ? "未检测" : x.score + " 分"}</span></div>
              <div class="tiny muted">${esc(x.created_at)} · ${esc(x.status === "checked" ? "已检测" : "待检测")}</div>
            </div>`).join("") || '<div class="small muted">还没有提交</div>'}
        </div>
        <div class="tiny muted" style="margin-top:10px">AI 检测为规则分析：检查材料完整性、网表规模、C 程序结构与说明，仅作初筛参考。</div>
      </div>
    </div>`);

  const uploadOne = async (f) => {
    const fd = new FormData();
    fd.append("file", f);
    const r = await fetch("/api/uploads", { method: "POST",
      headers: { Authorization: "Bearer " + S.token }, body: fd });
    const j = await r.json();
    if (!r.ok) throw new Error(j.detail || "上传失败");
    return j.url;
  };
  const upload = async (inputId) => {
    const el = $(inputId);
    const f = el.files && el.files[0];
    if (!f) return "";
    const fd = new FormData();
    fd.append("file", f);
    const r = await fetch("/api/uploads", { method: "POST",
      headers: { Authorization: "Bearer " + S.token }, body: fd });
    const j = await r.json();
    if (!r.ok) throw new Error(j.detail || "上传失败");
    $(inputId + "-name").textContent = f.name;
    return j.url;
  };
  const collect = async () => {
    const urls = {};
    for (const id of ["#hw-image", "#hw-eda", "#hw-net", "#hw-prog"]) {
      urls[id] = await upload(id);
    }
    const cpUrls = [];
    if (labTask) {
      for (let i = 0; i < labTask.checkpoints.length; i++) {
        const el = $(`#hw-cp-${i}`);
        const f = el && el.files && el.files[0];
        cpUrls.push(f ? await uploadOne(f) : "");
      }
    } else {
      const cpFiles = [...(($("#hw-cps") && $("#hw-cps").files) || [])];
      for (const f of cpFiles) cpUrls.push(await uploadOne(f));
    }
    return {
      task_id: taskId || null, project_id: projectId || null,
      lab_task_id: labId || null, mode: mode,
      checkpoints: cpUrls,
      title: $("#hw-title").value.trim() || "硬件与代码提交",
      job_id: ($("#hw-job") && $("#hw-job").value) ? +$("#hw-job").value : null,
      circuit_image: urls["#hw-image"], eda_file: urls["#hw-eda"],
      netlist_file: urls["#hw-net"], program_file: urls["#hw-prog"],
      description: $("#hw-desc").value.trim(),
      software: $("#hw-software").value.trim(),
      links: $("#hw-links").value.trim(),
      category: ($("#hw-cat") && $("#hw-cat").value) || cat,
      recording: urls["#hw-rec"],
    };
  };
  let currentId = null;
  $("#hw-save").onclick = async () => {
    try {
      const body = await collect();
      const r = await api("/api/hardware/submissions", { method: "POST", body });
      currentId = r.id;
      toast("已提交，点「AI 检测」获取评分");
      render();
    } catch (e) { toast(e.message, true); }
  };
  $("#hw-check").onclick = async () => {
    const out = $("#hw-result");
    out.innerHTML = '<div class="small muted">上传并检测中…</div>';
    try {
      const body = await collect();
      const r = await api("/api/hardware/submissions", { method: "POST", body });
      currentId = r.id;
      const chk = await api(`/api/hardware/submissions/${currentId}/ai-check`, { method: "POST" });
      const fb = chk.feedback || {};
      if (taskId) {
        try {
          await api(`/api/messages/tasks/${taskId}/submit`, { method: "POST", body: {
            content: `工程材料已提交，AI 检测 ${chk.score} 分（${fb.decision || ""}）`,
            attachment_url: chk.circuit_image || "", attachment_name: "电路预览图" } });
          toast("作业已同步提交");
        } catch (e) { toast("材料已保存，作业回写失败：" + e.message, true); }
      }
      out.innerHTML = `
        <div class="card tight" style="background:#fafafa;margin-top:6px">
          <div class="between"><b>AI 检测结果</b>
            <span class="tag ${chk.score >= 70 ? "green" : chk.score >= 45 ? "line" : "red"}">${chk.score} 分 · ${esc(fb.decision || "")}</span></div>
          <div class="row" style="gap:8px;flex-wrap:wrap;margin-top:8px">
            ${Object.entries(fb.dimensions || {}).map(([k, v]) => `<span class="tag line">${esc(k)} ${v}</span>`).join("")}
          </div>
          ${(fb.requirements || []).length ? `<div class="small" style="margin-top:8px"><b>任务需求达成：</b>
            <ul class="small" style="margin:4px 0 0 16px">${fb.requirements.map((r) => `<li style="color:${r.met === true ? "#1f9d55" : r.met === false ? "#c7000b" : "#888"}">${r.met === true ? "✓" : r.met === false ? "✗" : "—"} ${esc(r.label)}（${r.points} 分）· ${esc(r.evidence)}</li>`).join("")}</ul></div>` : ""}
          <ul class="small" style="margin:8px 0 0 16px">${(fb.feedback || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
        </div>`;
    } catch (e) { out.innerHTML = `<div class="small" style="color:var(--red)">${esc(e.message)}</div>`; }
  };
}

/* ---------------- AI 面试 ---------------- */
async function viewInterview() {
  if (!S.user) {
    layout("interview", `<div class="login-tip"><h3>登录后开始模拟面试</h3>
      <p>按岗位出题、语音作答、当场反馈</p>
      <button class="btn solid" id="tip-login">登录</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const iv = S.iv || {};
  if (!iv.state) {
    const opt = await api("/api/interview/options");
    let invites = [];
    try { invites = (await api("/api/interview/invites")).items || []; } catch (e) { invites = []; }
    const invq = new URLSearchParams((location.hash.split("?")[1] || ""));
    const invToken = invq.get("invite") || "";
    let inviteInfo = null;
    if (invToken) {
      try { inviteInfo = await api("/api/interview/invite/" + invToken); } catch (e) { inviteInfo = null; }
    }
    layout("interview", `
      <div class="section-head" style="margin-top:0"><div><h2>AI 面试</h2>
        <p>按岗位能力出题，支持和追问；语音转文字作答，结束给评分报告</p></div></div>
      <div style="display:flex;flex-direction:column;gap:14px">
        <div class="card">
          <b>开始一场面试</b>
          <div class="col" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
            ${inviteInfo ? `<div class="tiny muted" style="padding:6px 0">企业邀请已锁定：${esc(inviteInfo.job || "不绑定岗位")} · ${esc(inviteInfo.direction_label)}（不可更改）</div>` : `
            <select class="select" id="iv-job">
              <option value="">综合面试（不指定岗位）</option>
              ${opt.jobs.map((j) => `<option value="${j.id}">${esc(j.title)} · ${esc(j.company)}</option>`).join("")}
            </select>
            <select class="select" id="iv-dir">
              <option value="">综合方向</option>
              ${(opt.directed || []).map((x) => `<option value="${x.key}">${esc(x.label)}</option>`).join("")}
            </select>`}
            <div id="iv-res" class="tiny muted"></div>
            <button class="btn solid" id="iv-start">开始面试</button>
            <div class="tiny muted">可选综合方向或编程/计组/网络/硬件专项；编程方向含沙盒编码题，其他方向可先看实验室资源。</div>
          </div>
        </div>
        ${inviteInfo ? `<div class="card" style="border-color:var(--red)">
          <b>企业 AI 面试邀请</b>
          <div class="small muted" style="margin-top:6px">${esc(inviteInfo.title)} · ${esc(inviteInfo.job || "不绑定岗位")} · ${esc(inviteInfo.direction_label)}</div>
          <div class="tiny muted">有效期至 ${esc(inviteInfo.expires_at)}，状态：${esc(inviteInfo.status === "open" ? "待使用" : inviteInfo.status === "used" ? "已使用" : "已过期")}</div>
          <button class="btn solid" id="iv-invite-start" style="margin-top:10px">开始企业面试</button>
        </div>` : ""}
        ${!inviteInfo && invites.length ? `<div class="card">
          <b>企业发来的 AI 面试</b>
          <div style="margin-top:8px">
            ${invites.map((x) => `
              <div class="between" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
                <div><b class="small">${esc(x.title || "企业 AI 面试")}</b>
                  <div class="tiny muted">${esc(x.job || "不绑定岗位")} · ${esc(x.direction_label)} · 有效期至 ${esc(x.expires_at)}</div></div>
                <button class="btn sm solid" data-invite-start="${esc(x.token)}">开始</button>
              </div>`).join("")}
          </div>
        </div>` : ""}
        <div class="card" id="iv-device-card">
          <div class="between"><b>设备自检（建议先测）</b>
            <span class="tag line">摄像头 / 麦克风 / 屏幕共享</span></div>
          <div class="small muted" style="margin-top:6px;line-height:1.7">
            点击开始检测后：① 摄像头/麦克风弹窗点「允许」；② 屏幕共享弹窗底部选择「<b>整个屏幕</b>」（不要只选某个窗口）；③ 点「共享」。
          </div>
          <div class="row" style="gap:8px;margin-top:10px;align-items:center">
            <button class="btn solid" id="iv-test">开始设备检测</button>
            <span class="tiny muted" id="iv-test-state"></span>
          </div>
          <div id="iv-test-result" class="small" style="margin-top:8px"></div>
          <video id="iv-test-video" autoplay muted playsinline style="display:none;width:180px;border-radius:6px;margin-top:8px;background:#000"></video>
        </div>
        <div class="card">
          <b>我的面试记录</b>
          <div style="margin-top:8px">
            ${opt.history.map((h) => `
              <div class="between small" style="padding:7px 0;border-bottom:1px solid #f2f2f2">
                <span>${esc(h.title)} <span class="tiny muted">· ${h.date}</span></span>
                <span class="tag ${h.status === "done" ? "green" : "line"}">${h.status === "done" ? h.score + " 分" : "未完成"}</span>
              </div>`).join("") || '<div class="small muted">还没有记录</div>'}
          </div>
        </div>
      </div>`);
    $("#iv-test").onclick = async () => {
      const state = $("#iv-test-state");
      const box = $("#iv-test-result");
      const video = $("#iv-test-video");
      state.textContent = "检测中…";
      box.innerHTML = "";
      const rows = [];
      let cam = null, scr = null;
      try {
        cam = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        const v = cam.getVideoTracks()[0], a = cam.getAudioTracks()[0];
        const st = v.getSettings ? v.getSettings() : {};
        rows.push(`✅ 摄像头：${st.width || "?"}×${st.height || "?"}（${(v.label || "默认").slice(0, 24)}）`);
        rows.push(a ? "✅ 麦克风：已授权" : "❌ 麦克风：未检测到音频轨道");
        video.srcObject = cam;
        video.style.display = "block";
        video.play().catch(() => {});
      } catch (e) {
        rows.push("❌ 摄像头/麦克风：" + (e.name === "NotAllowedError" ? "你拒绝了权限，请在浏览器地址栏左侧允许后重试" : e.message));
      }
      try {
        scr = await navigator.mediaDevices.getDisplayMedia({ video: { displaySurface: "monitor" }, audio: false });
        const t = scr.getVideoTracks()[0];
        const st = t.getSettings ? t.getSettings() : {};
        const label = (t.label || "").toLowerCase();
        const whole = label.includes("screen") || label.includes("monitor") || label.includes("屏幕") || label.includes("entire");
        rows.push(`✅ 屏幕共享：${st.width || "?"}×${st.height || "?"}${whole ? "（看起来是整屏）" : "（请确认选的是整个屏幕，而不是单个窗口）"}`);
        t.onended = () => { $("#iv-test-state").textContent = "屏幕共享已停止"; };
      } catch (e) {
        rows.push("❌ 屏幕共享：" + (e.name === "NotAllowedError" ? "你取消了共享；面试时必须共享整个屏幕" : e.message));
        rows.push("👉 请再点一次「开始设备检测」，在弹窗底部选择「整个屏幕」，然后点「共享」。");
      }
      box.innerHTML = rows.map((r) => `<div style="margin-top:3px">${esc(r)}</div>`).join("");
      state.textContent = "检测完成";
      // 释放测试设备，避免占用摄像头
      setTimeout(() => {
        if (cam) cam.getTracks().forEach((t) => t.stop());
        if (scr) scr.getTracks().forEach((t) => t.stop());
        video.style.display = "none";
        video.srcObject = null;
      }, 6000);
    };
    const syncRes = () => {
      const key = $("#iv-dir") ? $("#iv-dir").value : (inviteInfo ? inviteInfo.direction : "");
      const dir = (opt.directed || []).find((x) => x.key === key);
      $("#iv-res").innerHTML = dir
        ? "本方向练习资源：" + dir.resources.map((r) => r.url
            ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.name)}</a>`
            : `<span>${esc(r.name)}</span>`).join(" · ")
        : "";
    };
    const ivq = new URLSearchParams((location.hash.split("?")[1] || ""));
    if (inviteInfo) {
      if ($("#iv-dir")) $("#iv-dir").value = inviteInfo.direction || "";
      if ($("#iv-job")) $("#iv-job").value = inviteInfo.job_id ? String(inviteInfo.job_id) : "";
      if ($("#iv-dir")) $("#iv-dir").disabled = true;
      if ($("#iv-job")) $("#iv-job").disabled = true;
    } else {
      if (ivq.get("direction") && $("#iv-dir")) $("#iv-dir").value = ivq.get("direction");
      if (ivq.get("job")) $("#iv-job").value = ivq.get("job");
    }
    if ($("#iv-dir")) $("#iv-dir").onchange = syncRes;
    syncRes();
    $("#iv-start").onclick = () => {
      const jobId = $("#iv-job").value ? +$("#iv-job").value : null;
      ivNotice(jobId, $("#iv-dir") ? $("#iv-dir").value : (inviteInfo ? inviteInfo.direction : ""));
    };
    const invStart = $("#iv-invite-start");
    if (invStart && inviteInfo) invStart.onclick = () => {
      ivNotice(inviteInfo.job_id, inviteInfo.direction, inviteInfo.token);
    };
    $$("[data-invite-start]").forEach((b) => b.onclick = () => {
      const x = invites.find((i) => i.token === b.dataset.inviteStart);
      if (x) ivNotice(x.job_id, x.direction, x.token);
    });
    return;
  }

  const st = iv.state;
  if (st.type === "done" || st.report) {
    if (S.ivStream && !S.ivStopped) {
      S.ivStopped = true;
      ivStopAll();
      setTimeout(() => { if (S.iv && location.hash.indexOf("interview") >= 0) render(); }, 600);
    }
    const r = st.report || st;
    if (!S.iv.showReport) {
      const answered = (r.turns || []).filter((x) => x.cat !== "追问").length;
      layout("interview", `
        <div class="iv-end">
          <div class="iv-end-check">✓</div>
          <h2>面试结束</h2>
          <p class="muted">本场面试已完成，感谢你的作答。</p>
          <div class="iv-end-stats">
            <div><b>${r.score}</b><span>综合得分</span></div>
            <div><b>${answered}</b><span>作答问题</span></div>
            <div><b>${S.ivLeave || (S.iv && S.iv.ivLeave) || 0}</b><span>离开页面</span></div>
            <div><b>${S.ivVideo ? "已生成" : "生成中"}</b><span>摄像头录像</span></div>
            <div><b>${S.ivScreenOn || S.ivScreenVideo ? "已开启" : "未授权"}</b><span>屏幕共享</span></div>
          </div>
          <div class="row" style="justify-content:center;gap:10px;flex-wrap:wrap;margin-top:18px">
            <button class="btn solid" id="iv-end-report">查看详细报告</button>
            ${S.ivVideo ? `<a class="btn" href="${S.ivVideo}" download="interview-camera.webm">⬇ 下载摄像头录像</a>` : ""}
            ${S.ivScreenVideo ? `<a class="btn" href="${S.ivScreenVideo}" download="interview-screen.webm">⬇ 下载屏幕录像</a>` : ""}
            <a class="btn" href="#/home">返回首页</a>
          </div>
          <div class="tiny muted" style="margin-top:10px">录像仅保存在本机，未上传服务器</div>
        </div>`);
      $("#iv-end-report").onclick = () => { S.iv.showReport = true; render(); };
      return;
    }
    layout("interview", `
      <div class="section-head" style="margin-top:0"><div><h2>面试报告</h2>
        <p>${esc(st.title || "")}</p></div>
        <button class="btn" id="iv-again">再来一场</button></div>
      <div class="card" style="margin-bottom:14px">
        <div class="between"><b>总分</b><b style="font-size:26px;color:var(--red)">${r.score}</b></div>
        <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(120px,1fr));margin-top:10px">
          ${(r.by_category || []).map((x) => `<div class="stat"><b>${x.score}</b><span>${esc(x.cat)}</span></div>`).join("")}
        </div>
        <div class="quiz-explain" style="margin-top:12px">${esc(r.advice || "")}</div>
        <div class="row" style="gap:10px;margin-top:10px;flex-wrap:wrap">
          <span class="tag ${S.ivLeave ? "red" : "green"}">面试中离开页面 ${S.ivLeave || 0} 次</span>
          ${S.ivVideo ? `<a class="btn sm" href="${S.ivVideo}" download="interview-full.webm">⬇ 下载整场录像</a>` : '<span class="tiny muted">录像生成中…</span>'}
        </div>
      </div>
      <div class="grid" style="grid-template-columns:1fr 1fr;align-items:start">
        <div class="card">
          <b>较弱的问题</b>
          <div style="margin-top:8px">
            ${(r.weak || []).map((w) => `<div style="padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div class="between small"><span>${esc(w.q)}</span><b>${w.score}</b></div>
              <div class="tiny muted">${esc(w.fb || "")}</div></div>`).join("") || '<div class="small muted">没有明显弱项</div>'}
          </div>
        </div>
        <div class="card">
          <b>下一步</b>
          <div style="margin-top:8px">
            ${(r.gaps || []).map((g) => `<div class="between small" style="padding:5px 0">
              <span>${esc(g.title)}</span><span class="tag line">${g.have}/${g.required}</span></div>`).join("") || '<div class="small muted">能力要求已满足</div>'}
            ${(r.courses || []).map((c) => `<div class="small" style="margin-top:6px"><a href="#/course/${c.id}" style="color:var(--red)">《${esc(c.title)}》</a></div>`).join("")}
          </div>
        </div>
      </div>`);
    $("#iv-again").onclick = () => { S.iv = null; render(); };
    return;
  }

  const q = st.question;
  S.ivText = "";
  layout("interview", `
    <div class="iv-head">
      <span class="tag red">${esc(q.cat)}</span>
      <span class="small muted">第 ${q.idx}/${q.total} 题 · 已答 ${st.progress.answered}</span>
      <span class="tiny muted" style="margin-left:auto">${S.ivStream ? "🎥 摄像头已开启 · 整场录制中" : "摄像头未开启"}</span>
      <button class="btn sm ghost" id="iv-quit" style="margin-left:10px">退出面试</button>
    </div>
    <div class="iv-stage">
      <div class="iv-stage-video">
        ${S.ivStream
          ? `<video id="iv-cam" autoplay muted playsinline></video>`
          : `<div class="iv-nocam">摄像头未开启<br><span class="tiny">请允许摄像头权限后重新开始面试</span></div>`}
        <div class="iv-interviewer">
          <div style="font-size:24px;line-height:1">🧑‍💼</div>
          <div class="tiny">AI 面试官</div>
          <div class="tiny" id="iv-interviewer-status" style="color:#9ca3af">正在听你回答…</div>
        </div>
        <span class="iv-rec-dot">● REC</span>
        <div class="iv-q-overlay"><b>Q${q.idx}</b> ${esc(q.q)}</div>
      </div>
      <aside class="iv-side">
        <div class="iv-side-label">面试官提问</div>
        <div class="iv-question">${esc(q.q)}</div>
        ${q.lab ? `
          <div class="iv-side-label" style="margin-top:12px">实操任务（真实工具）</div>
          <div class="small" style="font-weight:600">${esc(q.lab.title)}</div>
          <div class="tiny muted" style="margin-top:4px">${esc(q.lab.formats)}</div>
          <div class="small" style="margin-top:6px">${q.lab.requirements.map((r) => `<span class="tag line" style="margin:2px 3px 2px 0">${esc(r.label)} ${r.points}</span>`).join("")}</div>
          <div class="tiny muted" style="margin-top:4px">节点：${q.lab.checkpoints.join(" → ")}</div>
          <div class="tiny muted" style="margin-top:6px">在真实工具中完成后，按节点上传截图 + 工程文件（面试全程录屏中）。</div>
          <input type="file" id="iv-lab-files" multiple style="margin-top:6px">
          <input type="file" id="iv-lab-cps" accept="image/*" multiple style="margin-top:6px">
          <button class="btn solid" id="iv-lab-submit" style="width:100%;margin-top:8px">上传材料并提交</button>
          <div class="tiny muted" id="iv-lab-state" style="margin-top:4px"></div>` : q.code ? `
          <div class="iv-side-label" style="margin-top:12px">代码作答（编程题）</div>
          <div class="iv-code-cta">面试官：请打开屏幕中间的沙盒进行代码编写，完成后点「提交并返回」。</div>
          <button class="btn solid" id="iv-open-sandbox" style="width:100%;margin-top:10px">🧪 打开编程沙盒</button>` : `
          <div class="iv-side-label" style="margin-top:12px">你的回答（语音转文字，不可编辑）</div>
          <div class="iv-transcript" id="iv-transcript">开始说话，这里会实时显示你的回答文字…</div>
          <div class="tiny muted" id="iv-voice-state">🎤 麦克风已开启，正在听…</div>
          <div style="margin-top:8px">
            <button class="btn sm ghost" id="iv-type-toggle" type="button">改用文字作答</button>
            <textarea class="textarea" id="iv-type" rows="3" style="display:none;margin-top:6px" placeholder="在这里输入回答，HR 与技术面试官都会看到文字版"></textarea>
          </div>`}
        <div class="row" style="justify-content:space-between;margin-top:12px">
          <button class="btn sm ghost" id="iv-restart">${q.code ? "查看面试录像说明" : "重新说"}</button>
          ${q.code
            ? '<span class="tiny muted">在沙盒里完成并提交</span>'
            : '<button class="btn solid" id="iv-submit" disabled>提交回答</button>'}
        </div>
      </aside>
    </div>`);

  if (S.ivStream) { const v = $("#iv-cam"); if (v) v.srcObject = S.ivStream; }
  const quitBtn = $("#iv-quit");
  if (quitBtn) quitBtn.onclick = ivConfirmQuit;

  // AI 面试官小窗：可拖动（位置记住）
  (() => {
    const box = $(".iv-stage-video"), win = $(".iv-interviewer");
    if (!box || !win) return;
    if (S.ivPos) { win.style.right = "auto"; win.style.left = S.ivPos.x + "px"; win.style.top = S.ivPos.y + "px"; }
    let drag = null;
    win.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      const r = win.getBoundingClientRect();
      drag = { dx: e.clientX - r.left, dy: e.clientY - r.top };
      try { win.setPointerCapture(e.pointerId); } catch (err) {}
      win.style.cursor = "grabbing";
    });
    win.addEventListener("pointermove", (e) => {
      if (!drag) return;
      const b = box.getBoundingClientRect(), r = win.getBoundingClientRect();
      let x = e.clientX - b.left - drag.dx;
      let y = e.clientY - b.top - drag.dy;
      x = Math.max(6, Math.min(b.width - r.width - 6, x));
      y = Math.max(6, Math.min(b.height - r.height - 6, y));
      win.style.right = "auto";
      win.style.left = x + "px";
      win.style.top = y + "px";
    });
    const stop = () => {
      if (!drag) return;
      drag = null;
      win.style.cursor = "move";
      S.ivPos = { x: parseFloat(win.style.left) || 0, y: parseFloat(win.style.top) || 0 };
    };
    win.addEventListener("pointerup", stop);
    win.addEventListener("pointercancel", stop);
  })();

  if (!q.code && !q.lab) {
    const box = $("#iv-transcript"), state = $("#iv-voice-state");
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    let rec = null, want = true;
    const paint = () => {
      box.textContent = S.ivText || "开始说话，这里会实时显示你的回答文字…";
      $("#iv-submit").disabled = (S.ivText || "").trim().length < 4;
    };
    const start = () => {
      if (!SR || !want) return;
      try {
        rec = new SR(); rec.lang = "zh-CN"; rec.continuous = true; rec.interimResults = false;
        rec.onresult = (ev) => {
          for (let i = ev.resultIndex; i < ev.results.length; i++) {
            if (ev.results[i].isFinal) S.ivText = (S.ivText ? S.ivText + " " : "") + ev.results[i][0].transcript;
          }
          paint();
        };
        rec.onerror = (e) => { if (state) state.textContent = "语音识别错误：" + e.error + "（可点「重新说」再试）"; };
        rec.onend = () => { if (want) setTimeout(() => { if (want) start(); }, 400); };
        rec.start();
        if (state) state.textContent = "🎤 麦克风已开启，正在听…（停顿约 1.4 秒自动停止）";
      } catch (e) { if (state) state.textContent = "无法启动语音识别：" + e.message; }
    };
    const startVad = () => {
      if (S.ivVad) { S.ivVad(); S.ivVad = null; }
      if (!S.ivStream) return;
      S.ivVad = ivStartVad(S.ivStream, () => {
        if ((S.ivText || "").length >= 4) {
          want = false;
          try { rec && rec.stop(); } catch (e) {}
          if (state) state.textContent = "检测到停顿，已停止录音（点「重新说」继续）";
          const b = $("#iv-submit"); if (b) b.disabled = (S.ivText || "").trim().length < 4;
        }
      });
    };
    paint();
    start();
    startVad();
    $("#iv-type-toggle").onclick = () => {
      const ta = $("#iv-type");
      const show = ta.style.display === "none";
      ta.style.display = show ? "block" : "none";
      if (show) {
        ta.value = S.ivText || "";
        ta.focus();
        if (S.ivStopRec) S.ivStopRec();
        $("#iv-voice-state").textContent = "已切换为文字作答（提交后 HR 与技术面试官可见）";
      }
    };
    $("#iv-type").oninput = (e) => {
      S.ivText = e.target.value;
      $("#iv-submit").disabled = (S.ivText || "").trim().length < 4;
    };
    $("#iv-restart").onclick = () => {
      want = false;
      try { rec && rec.stop(); } catch (e) {}
      if (S.ivVad) { S.ivVad(); S.ivVad = null; }
      S.ivText = ""; paint();
      setTimeout(() => { want = true; start(); startVad(); }, 300);
    };
    S.ivStopRec = () => {
      want = false;
      try { rec && rec.stop(); } catch (e) {}
      if (S.ivVad) { S.ivVad(); S.ivVad = null; }
    };
  }

  const runBtn = $("#iv-run");
  if (runBtn) runBtn.onclick = () => {
    const code = $("#iv-answer").value;
    const src = `self.onmessage = (e) => {
      const { code, tests, fn } = e.data;
      let f;
      try { f = new Function(code + "\\nreturn " + fn + ";")(); }
      catch (err) { self.postMessage({ fatal: String(err), results: [] }); return; }
      const results = tests.map((t) => {
        try { const out = f.apply(null, t.args); return { ok: JSON.stringify(out) === JSON.stringify(t.expect), got: out }; }
        catch (err) { return { ok: false, error: String(err) }; }
      });
      self.postMessage({ results });
    };`;
    const w = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
    const timer = setTimeout(() => { w.terminate(); $("#iv-run-result").textContent = "超时（3 秒）"; }, 3000);
    w.onmessage = (e) => {
      clearTimeout(timer);
      const d = e.data || {};
      if (d.fatal) { $("#iv-run-result").textContent = "代码错误：" + d.fatal; return; }
      const passed = (d.results || []).filter((r) => r.ok).length;
      const total = (d.results || []).length;
      S.ivCode = { passed, total };
      $("#iv-run-result").innerHTML = (d.results || []).map((r, i) =>
        `<span class="tag ${r.ok ? "green" : "red"}">用例 ${i + 1} ${r.ok ? "通过" : "失败"}</span>`).join(" ")
        + `<span class="small" style="margin-left:6px">${passed}/${total}</span>`;
      w.terminate();
    };
    w.postMessage({ code, tests: st.question.code.tests, fn: st.question.code.fn });
  };

  const submitBtn = $("#iv-submit");
  if (submitBtn) submitBtn.onclick = async () => {
    try {
      if (S.ivStopRec) S.ivStopRec();
      const r = await api(`/api/interview/${st.session_id}/answer`, {
        method: "POST", body: { answer: S.ivText || "" } });
      if (r.feedback) toast(`本题 ${r.feedback.score} 分：${r.feedback.feedback}`);
      S.iv = { state: r, t0: Date.now() };
      render();
    } catch (e) { toast(e.message, true); }
  };
  if (q.lab) {
    $("#iv-lab-submit").onclick = async () => {
      const state = $("#iv-lab-state");
      state.textContent = "上传中…";
      try {
        const up = async (f) => {
          const fd = new FormData();
          fd.append("file", f);
          const r = await fetch("/api/uploads", { method: "POST",
            headers: { Authorization: "Bearer " + S.token }, body: fd });
          const j = await r.json();
          if (!r.ok) throw new Error(j.detail || "上传失败");
          return j.url;
        };
        const files = [...($("#iv-lab-files").files || [])];
        const cps = [...($("#iv-lab-cps").files || [])];
        const urls = [];
        for (const f of files) urls.push(await up(f));
        const cpUrls = [];
        for (const f of cps) cpUrls.push(await up(f));
        state.textContent = "AI 检测中…";
        const sub = await api("/api/hardware/submissions", { method: "POST", body: {
          title: q.lab.title, lab_task_id: q.lab.id, mode: "interview",
          program_file: urls[0] || "", checkpoints: cpUrls,
          description: "面试实操材料：" + q.lab.title } });
        const chk = await api(`/api/hardware/submissions/${sub.id}/ai-check`, { method: "POST" });
        const fb = chk.feedback || {};
        const r = await api(`/api/interview/${st.session_id}/answer`, {
          method: "POST", body: {
            answer: `已完成实操：${q.lab.title}；AI 检测 ${chk.score} 分（${fb.decision || ""}）`,
            passed: chk.score, total: 100 } });
        toast(`实操 ${chk.score} 分已提交`);
        S.iv = { state: r, t0: Date.now() };
        render();
      } catch (e) { state.textContent = "提交失败：" + e.message; }
    };
  }
  if (q.code) {
    $("#iv-open-sandbox").onclick = () => ivSandbox(st, q);
    $("#iv-restart").onclick = () => toast("本场面试持续录像，请直接在沙盒中完成代码");
  }
}


/* 面试退出与隐私清理：停摄像头/麦克风、清录像与作答 */
function ivCleanup(revokeVideo) {
  if (S.ivVad) { try { S.ivVad(); } catch (e) {} S.ivVad = null; }
  ivStopAll();
  if (revokeVideo && S.ivVideo) { try { URL.revokeObjectURL(S.ivVideo); } catch (e) {} }
  S.ivVideo = null; S.ivChunks = null; S.ivText = "";
  S.iv = null; S.ivLeave = 0; S.ivLeaving = false; S.ivPos = null;
}
function ivEndAndLeave() {
  ivCleanup(true);
  location.hash = "#/home";
  render();
  toast("面试已退出，摄像头与麦克风已关闭");
}
function ivConfirmQuit() {
  if (document.querySelector("#iv-quit-mask")) return;
  const mask = document.createElement("div");
  mask.id = "iv-quit-mask";
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <b style="font-size:17px">退出本场面试？</b>
      <p class="small" style="margin:8px 0 4px">退出后会立即关闭摄像头和麦克风、停止录像，并清除本场面试的临时数据；已生成的录像不会上传服务器。</p>
      <div class="row" style="justify-content:flex-end;margin-top:12px">
        <button class="btn" id="iv-quit-no">继续面试</button>
        <button class="btn solid" id="iv-quit-yes">退出并关闭权限</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  $("#iv-quit-no").onclick = () => mask.remove();
  $("#iv-quit-yes").onclick = () => { mask.remove(); ivEndAndLeave(); };
}

/* ---------------- 编程沙盒（面试内） ---------------- */
function ivSandbox(st, q) {
  S.sbCode = null;
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between"><b style="font-size:17px">🧪 编程沙盒</b>
        <button class="btn sm ghost" data-close>关闭</button></div>
      <div class="tiny muted" style="margin:6px 0 8px">${esc(q.q)}</div>
      <textarea class="textarea" id="sb-code" rows="12" spellcheck="false"
        style="font-family:Consolas,Menlo,monospace;font-size:13px;line-height:1.6">${esc(q.code.starter)}</textarea>
      <div class="row" style="gap:10px;margin-top:8px">
        <button class="btn" id="sb-run">▶ 运行测试</button>
        <button class="btn sm ghost" id="sb-hint">💡 提示</button>
        <span class="small" id="sb-result">在浏览器内执行，3 秒超时，不会上传代码</span>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px">
        <button class="btn" data-close>取消</button>
        <button class="btn solid" id="sb-submit">提交并返回面试</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const status = $("#iv-interviewer-status");
  if (status) status.textContent = "请稍等一下…";
  const close = () => { mask.remove(); if (status) status.textContent = "正在听你回答…"; };
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  $$("[data-close]", mask).forEach((b) => b.onclick = close);

  const src = `self.onmessage = (e) => {
    const { code, tests, fn } = e.data;
    let f;
    try { f = new Function(code + "\\nreturn " + fn + ";")(); }
    catch (err) { self.postMessage({ fatal: String(err), results: [] }); return; }
    const results = tests.map((t) => {
      try { const out = f.apply(null, t.args); return { ok: JSON.stringify(out) === JSON.stringify(t.expect), got: out }; }
      catch (err) { return { ok: false, error: String(err) }; }
    });
    self.postMessage({ results });
  };`;

  $("#sb-hint", mask).onclick = () => {
  $("#sb-result", mask).innerHTML = "思路：先建一个空对象 {}，遍历字符串每个字符，用 obj[ch] = (obj[ch] || 0) + 1 计数，最后 return 这个对象。空字符串会自然返回 {}；先跑一遍测试再提交，写错也可以直接提交（按通过数计分）。";
};

$("#sb-run", mask).onclick = () => {
    const code = $("#sb-code", mask).value;
    const w = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
    const timer = setTimeout(() => { w.terminate(); $("#sb-result", mask).textContent = "超时（3 秒），检查死循环"; }, 3000);
    w.onmessage = (e) => {
      clearTimeout(timer);
      const d = e.data || {};
      if (d.fatal) { $("#sb-result", mask).textContent = "代码错误：" + d.fatal; return; }
      const passed = (d.results || []).filter((r) => r.ok).length;
      const total = (d.results || []).length;
      S.sbCode = { passed, total };
      $("#sb-result", mask).innerHTML = (d.results || []).map((r, i) =>
        `<span class="tag ${r.ok ? "green" : "red"}">用例 ${i + 1} ${r.ok ? "通过" : "失败"}</span>`).join(" ")
        + `<span class="small" style="margin-left:6px">${passed}/${total} 通过</span>`;
      w.terminate();
    };
    w.postMessage({ code, tests: q.code.tests, fn: q.code.fn });
  };

  $("#sb-submit", mask).onclick = async () => {
    if (!S.sbCode) S.sbCode = { passed: 0, total: (q.code.tests || []).length || 1 };
    try {
      const r = await api(`/api/interview/${st.session_id}/answer`, {
        method: "POST", body: {
          answer: $("#sb-code", mask).value,
          passed: S.sbCode.passed, total: S.sbCode.total } });
      if (r.feedback) toast(`编程题 ${r.feedback.score} 分：${r.feedback.feedback}`);
      close();
      S.iv = { state: r, t0: Date.now() };
      render();
    } catch (e) { toast(e.message, true); }
  };
}

function ivAskLeave() {
  if (document.querySelector("#iv-leave-mask")) return;
  const mask = document.createElement("div");
  mask.id = "iv-leave-mask";
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal">
      <b style="font-size:17px">面试进行中</b>
      <p class="small" style="margin:8px 0 4px">离开此页会结束本场面试，整场录像仅保存在本机，不会保存到服务器。</p>
      <div class="row" style="justify-content:flex-end;margin-top:12px">
        <button class="btn" id="iv-stay">继续面试</button>
        <button class="btn solid" id="iv-leave">结束并离开</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  $("#iv-stay").onclick = () => mask.remove();
  $("#iv-leave").onclick = () => {
    mask.remove();
    ivEndAndLeave();
  };
}

/* 本地能量 VAD（Silero VAD 的离线回退）：静音约 1.4 秒触发一次回停 */
function ivStartVad(stream, onSilence) {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!stream || !AC) return null;
  try {
    const ctx = new AC();
    const an = ctx.createAnalyser(); an.fftSize = 1024;
    ctx.createMediaStreamSource(stream).connect(an);
    const buf = new Uint8Array(an.fftSize);
    let speaking = false, last = Date.now(), stopped = false, raf = 0;
    const tick = () => {
      if (stopped) return;
      an.getByteTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) { const v = (buf[i] - 128) / 128; sum += v * v; }
      const rms = Math.sqrt(sum / buf.length);
      const now = Date.now();
      if (rms > 0.025) { speaking = true; last = now; }
      else if (speaking && now - last > 1400) { speaking = false; onSilence(); }
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => { stopped = true; cancelAnimationFrame(raf); try { ctx.close(); } catch (e) {} };
  } catch (e) { return null; }
}
/* 面试监考：切换页面计数 + 离开页面清理摄像头 */
document.addEventListener("visibilitychange", () => {
  if (document.hidden && S.iv && S.iv.state && S.iv.state.type !== "done") {
    S.ivLeave = (S.ivLeave || 0) + 1;
    toast("检测到切换页面，已记录（第 " + S.ivLeave + " 次）", true);
  }
});
window.addEventListener("hashchange", () => {
  if (location.hash.startsWith("#/interview")) return;
  if (S.iv && S.iv.state && S.iv.state.type !== "done" && !S.ivLeaving) {
    location.hash = "#/interview";
    ivAskLeave();
    return;
  }
  ivCleanup(true);
});
window.addEventListener("pagehide", () => { if (S.iv) { try { ivCleanup(false); } catch (e) {} } });
window.addEventListener("beforeunload", (e) => {
  if (S.iv && S.iv.state && S.iv.state.type !== "done") {
    e.preventDefault();
    e.returnValue = "面试进行中，确定离开页面？";
    return e.returnValue;
  }
});
