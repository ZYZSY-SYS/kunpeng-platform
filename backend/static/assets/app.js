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
  const resp = await fetch(API + path, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
  });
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
        <button class="btn sm ghost" id="lg-fill">填入演示账号</button>
        <span class="tiny muted">student01 / Student@2026</span>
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
      if (!d.user.goal) setTimeout(goalOnboarding, 250);
      if (onDone) onDone(); else render();
    } catch (e) {
      showErr(e.status === 401 ? "账号或密码错误（密码区分大小写）" : (e.message || "登录失败"));
      btn.disabled = false; btn.textContent = "登录";
    }
  };
  $("#lg-go", mask).onclick = go;
  $("#lg-fill", mask).onclick = () => {
    $("#lg-u", mask).value = "student01";
    $("#lg-p", mask).value = "Student@2026"; showErr("");
  };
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
  ["competencies", "能力", "#/competencies"],
  ["milestones", "里程碑", "#/milestones"],
  ["jobs", "岗位", "#/jobs"],
  ["resources", "资源", "#/resources"],
  ["community", "社区", "#/community"],
  ["battle", "刷题", "#/battle"],
  ["projects", "项目", "#/projects"],
];

function header(active) {
  const nav = NAVS.map(([k, label, href]) =>
    `<a href="${href}" class="${active === k ? "on" : ""}">${label}</a>`).join("");
  const right = S.user
    ? `<div class="user-wrap">
         <div class="user-chip" id="user-chip"><span class="avatar">${esc(S.user.name.slice(-1))}</span>
           <span>${esc(S.user.name)}</span><span class="tiny muted">▾</span></div>
         <div class="user-menu" id="user-menu">
           <a href="#/workbench">工作台</a>
           <a href="#/goals">学习目标</a>
           <a href="#/evidence">证据中心</a>
           ${["teacher", "admin", "hr"].includes(S.user.role) ? '<a href="/admin">教学端</a>' : ""}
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
        ${right}
      </div>
    </div>
  </header>`;
}

const footer = () => `
  <footer class="site-foot"><div class="inner">
    <span>© 2026 鲲鹏创新人才培养平台 · 教学演示用途</span>
    <span>课程与能力数据为演示内容 ｜ <a href="/admin" style="color:var(--red)">教学端</a></span>
  </div></footer>`;

function layout(active, body) {
  $("#app").innerHTML = header(active) + `<main class="page">${body}</main>` + footer();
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
    catch (e) { S.token = ""; localStorage.removeItem("kp_token"); }
  }
  const raw = location.hash.replace(/^#\/?/, "") || "home";
  const parts = raw.split("/");
  const view = parts[0] || "home";
  try {
    if (view === "home") await viewHome();
    else if (view === "courses") await viewCourses();
    else if (view === "course") await viewCourse(+parts[1]);
    else if (view === "lesson") await viewLesson(+parts[1]);
    else if (view === "competencies") await viewCompetencies();
    else if (view === "milestones") await viewMilestones();
    else if (view === "jobs") await viewJobs();
    else if (view === "resources") await viewResources();
    else if (view === "community") await viewCommunity();
    else if (view === "topic") await viewTopic(+parts[1]);
    else if (view === "goals") await viewGoals();
    else if (view === "battle") await viewBattle(parts[1]);
    else if (view === "projects") await viewProjects(parts[1]);
    else if (view === "evidence") await viewEvidence();
    else if (view === "profile") await viewProfile();
    else if (view === "workbench") await viewWorkbench();
    else if (view === "path") await viewPath();
    else { location.hash = "#/home"; }
  } catch (e) {
    layout("", `<div class="empty"><span class="ico">!</span>${esc(e.message)}</div>`);
  }
  window.scrollTo(0, 0);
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
    return `<text x="${x}" y="${y}" text-anchor="middle" font-size="10.5" fill="#6b6b6b">${esc(d)}</text>`;
  }).join("");
  return `<svg viewBox="0 0 320 300" width="100%" style="max-width:330px">
    ${rings}${axes}
    <polygon points="${poly}" fill="rgba(199,0,11,.10)" stroke="#c7000b" stroke-width="1.6"/>
    ${dots}${labels}</svg>`;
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
        <div>${c.contributions.slice(0, 2).map((x) => `<span class="tag red">${esc(x.code)} +${x.weight}</span>`).join(" ")}</div>
        <div class="foot"><span>${c.lesson_count} 节 · ${c.hours} 课时</span>
          <span>${esc(c.domain)}</span></div>
      </div>
    </article>`;
  layout("home", `
    <section class="hero2">
      <div class="inner">
        <div>
          <h1>以能力为尺，培养<br><em>鲲鹏生态</em>可用之才</h1>
          <p class="lead">${comps.stats.total} 个能力项、${courses.items.length} 门课程、${ms.items.length} 个里程碑。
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
            <div><b>${ms.items.length}</b><span>个里程碑</span></div>
            <div><b>${jobs.stats.total}</b><span>个岗位</span></div>
          </div>
        </div>
        <div class="hero-art">
          <h3>能力雷达（示例）</h3>
          <div class="sub">登录后显示你的真实分数</div>
          ${radarSvg(comps.items)}
          <div class="art-foot"><span>满分 100</span><span>数据来自能力证据</span></div>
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
      <div class="section-head"><div><h2>能力里程碑</h2><p>一组能力项达到阈值即达成，可生成达标路径</p></div>
        <a href="#/milestones">全部里程碑 →</a></div>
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
  $$("[data-domain]").forEach((el) => el.onclick = () => {
    S.filter.domain = el.dataset.domain; location.hash = "#/competencies";
  });
}

/* ---------------- 课程 ---------------- */
async function viewCourses() {
  const params = new URLSearchParams();
  if (S.filter.domain) params.set("domain", S.filter.domain);
  if (S.filter.kind) params.set("kind", S.filter.kind);
  if (S.filter.level) params.set("level", S.filter.level);
  if (S.filter.discipline) params.set("discipline", S.filter.discipline);
  if (S.filter.q) params.set("q", S.filter.q);
  const d = await api("/api/courses" + (params.toString() ? "?" + params : ""));
  const cards = d.items.map((c) => `
    <article class="course" data-course="${c.id}">
      <div class="top" style="background:linear-gradient(135deg,${c.color_from || "#c7000b"},${c.color_to || "#8a0007"})">
        <span class="em">${c.emoji || "▤"}</span>
        <span class="kind">${esc(c.kind)}</span>
      </div>
      <div class="body">
        <h3>${esc(c.title)}</h3>
        <div class="sub">${esc(c.subtitle || "")}</div>
        <div>${c.contributions.slice(0, 3).map((x) => `<span class="tag red">${esc(x.code)} +${x.weight}</span>`).join(" ")}</div>
        <div class="foot"><span>${c.lesson_count} 节 · ${c.hours} 课时</span>
          <span>${c.progress != null ? "已学 " + c.progress + "%" : esc(c.domain)}</span></div>
      </div>
    </article>`).join("");
  layout("courses", `
    <div class="section-head" style="margin-top:0"><div><h2>课程资源</h2>
      <p>共 ${d.items.length} 门课程，完成整门课即生成对应的能力证据</p></div></div>
    <div class="card tight" style="margin-bottom:18px">
      <div class="row" style="flex-wrap:wrap;gap:6px;margin-bottom:8px">
        <span class="small muted">层级</span>
        ${["", "入门", "进阶", "实战"].map((lv) =>
          `<button class="btn sm ${S.filter.level === lv ? "solid" : ""}" data-lv="${lv}">${lv || "全部"}</button>`).join("")}
        <span class="small muted" style="margin-left:12px">学科</span>
        ${["", ...d.disciplines.map((x) => x.code)].map((code) =>
          `<button class="btn sm ${S.filter.discipline === code ? "solid" : ""}" data-disc="${esc(code)}">${code || "全部"}</button>`).join("")}
      </div>
      <div class="row" style="flex-wrap:wrap;gap:6px">
        <span class="small muted">方向</span>
        ${["", ...d.domains.map((x) => x.code)].map((code) =>
          `<button class="btn sm ${S.filter.domain === code ? "solid" : ""}" data-dom="${esc(code)}">${code || "全部"}</button>`).join("")}
        <div class="grow"></div>
        <select class="select" id="c-kind" style="width:130px">
          <option value="">全部形式</option>
          ${["理论", "实验", "理论+实验", "项目"].map((k) =>
            `<option ${S.filter.kind === k ? "selected" : ""}>${k}</option>`).join("")}
        </select>
      </div>
    </div>
    <div class="course-grid">${cards || '<div class="empty">没有匹配课程</div>'}</div>
  `);
  $$("[data-dom]").forEach((b) => b.onclick = () => { S.filter.domain = b.dataset.dom; render(); });
  $$("[data-lv]").forEach((b) => b.onclick = () => { S.filter.level = b.dataset.lv; render(); });
  $$("[data-disc]").forEach((b) => b.onclick = () => { S.filter.discipline = b.dataset.disc; render(); });
  $("#c-kind").onchange = (e) => { S.filter.kind = e.target.value; render(); };
  $$("[data-course]").forEach((el) => el.onclick = () => { location.hash = "#/course/" + el.dataset.course; });
}

async function viewCourse(id) {
  const d = await api("/api/courses/" + id);
  const c = d.course;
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
        </div>
        <h1 style="margin:0 0 6px;font-size:24px">${esc(c.emoji)} ${esc(c.title)}</h1>
        <p class="muted" style="margin:0 0 14px">${esc(c.subtitle || "")}</p>
        <p class="small" style="color:var(--ink-2)">${esc(c.summary || "")}</p>
        <hr class="hr">
        <b class="small">这门课贡献哪些能力</b>
        <div style="margin-top:8px">
          ${c.contributions.map((x) => `
            <div class="between" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <span class="small"><span class="mono tiny muted">${esc(x.code)}</span> ${esc(x.title)}</span>
              <span class="tag red">+${x.weight}</span>
            </div>`).join("")}
        </div>
        <div class="small muted" style="margin-top:12px">讲师：${esc(d.teacher.name || "-")} ${esc(d.teacher.major || "")}</div>
        <div class="row" style="margin-top:16px">
          ${d.enrolled
            ? `<button class="btn solid" id="go-learn">继续学习</button><span class="small muted">当前 ${d.progress}%</span>`
            : `<button class="btn solid" id="enroll">开始学习</button>`}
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
    if (!d.enrolled) { toast("请先点开始学习", true); return; }
    location.hash = "#/lesson/" + el.dataset.lesson;
  });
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
            ${d.contributions.map((x) => `<span class="tag">${esc(x.code)} +${x.weight}</span>`).join("")}
          </div>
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
        ${r.badges_earned.length ? `<div class="tiny muted">达成里程碑：${r.badges_earned.map((b) => esc(b.milestone)).join("、")}</div>` : ""}`;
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
    if (r.badges_earned.length) msg += "；达成里程碑：" + r.badges_earned.map((b) => b.milestone).join("、");
    toast(msg);
    if (d.next_id) location.hash = "#/lesson/" + d.next_id; else render();
  };
}

/* ---------------- 能力地图 ---------------- */
async function viewCompetencies() {
  const d = await api("/api/competencies");
  const filter = S.filter.domain;
  const disc = S.compDisc || "";
  let items = filter ? d.items.filter((i) => i.domain === filter) : d.items;
  if (disc) items = items.filter((i) => i.discipline === disc);
  const cards = items.map((i) => `
    <div class="comp" data-comp="${esc(i.code)}">
      <div class="between"><span class="code">${esc(i.code)}</span>
        <span class="level ${levelCls(i.score)}">${S.user ? levelText(i.score) : "登录查看"}</span></div>
      <h3>${esc(i.title)}</h3>
      <div class="score"><b>${S.user ? i.score : "—"}</b><span>/ 100 · ${esc(i.level)}</span></div>
      <div class="bar"><i style="width:${S.user ? i.score : 0}%"></i></div>
      <div class="between small muted" style="margin-top:8px">
        <span>${i.covered_by} 门课程覆盖</span>
        <span>${i.prereqs.length ? "前置 " + i.prereqs.length + " 项" : "无前置"}</span></div>
    </div>`).join("");
  layout("competencies", `
    <div class="section-head" style="margin-top:0"><div><h2>能力地图</h2>
      <p>${d.stats.total} 个能力项、${d.domains.length} 个方向；分数只来自证据，登录后可反查</p></div>
      ${S.user ? `<span class="tag red">平均 ${d.stats.avg} 分</span>` : `<button class="btn sm solid" id="cp-login">登录查看我的分数</button>`}</div>
    <div class="card tight" style="margin-bottom:16px">
      <div class="row" style="flex-wrap:wrap;gap:6px;margin-bottom:8px">
        <span class="small muted">学科</span>
        <button class="btn sm ${disc ? "" : "solid"}" data-cdisc="">全部</button>
        ${(d.disciplines || []).map((x) => `<button class="btn sm ${disc === x.code ? "solid" : ""}"
          data-cdisc="${esc(x.code)}">${esc(x.code)} ${x.count}</button>`).join("")}
        <div class="grow"></div>
        <button class="btn sm" id="cmp-toggle">对比同届</button>
      </div>
      <div class="row" style="flex-wrap:wrap;gap:6px">
        <button class="btn sm ${filter ? "" : "solid"}" data-dom="">全部方向 ${d.stats.total}</button>
        ${d.domains.map((dm) => `<button class="btn sm ${filter === dm.code ? "solid" : ""}" data-dom="${esc(dm.code)}">${esc(dm.emoji)} ${esc(dm.name)}</button>`).join("")}
      </div>
    </div>
    <div class="comp-grid">${cards}</div>
    <div id="cmp-box" style="margin-top:20px"></div>
  `);
  $$("[data-cdisc]").forEach((b) => b.onclick = () => { S.compDisc = b.dataset.cdisc; render(); });
  $("#cmp-toggle").onclick = async () => {
    const box = $("#cmp-box");
    if (box.innerHTML) { box.innerHTML = ""; return; }
    const cmp = await api("/api/compare");
    box.innerHTML = `
      <div class="card">
        <div class="between"><b>我 vs 同届（${cmp.cohort_size} 人）</b>
          <span class="tiny muted">红色=我，灰色=同届均值</span></div>
        <div style="margin-top:10px">
          ${cmp.items.sort((a, b) => b.diff - a.diff).map((x) => `
            <div class="cmp">
              <span><span class="mono tiny muted">${esc(x.code)}</span> ${esc(x.title)}</span>
              <div class="bars"><i class="me" style="width:${Math.min(100, x.mine)}%"></i>
                <i class="co" style="width:${Math.min(100, x.cohort)}%"></i></div>
              <span class="tiny muted">${x.mine} / ${x.cohort}</span>
              <span class="${x.diff >= 0 ? "plus" : "minus"}">${x.diff >= 0 ? "+" : ""}${x.diff}</span>
            </div>`).join("")}
        </div>
      </div>`;
  };
  const cl = $("#cp-login"); if (cl) cl.onclick = () => needLogin();
  $$("[data-dom]").forEach((b) => b.onclick = () => { S.filter.domain = b.dataset.dom; render(); });
  $$("[data-comp]").forEach((el) => el.onclick = () => competencyModal(el.dataset.comp));
}

async function competencyModal(code) {
  const d = await api("/api/competencies/" + encodeURIComponent(code));
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:6px">
        <div><span class="mono small muted">${esc(d.item.code)}</span>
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

/* ---------------- 里程碑 ---------------- */
async function viewMilestones() {
  const d = await api("/api/milestones");
  const cards = d.items.map((m) => `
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
            <span>${esc(r.code)} ${esc(r.title)}</span>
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
  layout("milestones", `
    <div class="section-head" style="margin-top:0"><div><h2>能力里程碑</h2>
      <p>一组能力项达到阈值即达成，达成即发放可追溯徽章</p></div>
      ${S.user ? `<span class="tag red">已达成 ${d.stats.achieved}/${d.stats.total}</span>` : `<button class="btn sm solid" id="ms-login">登录查看我的进度</button>`}</div>
    <div class="grid g2">${cards}</div>
  `);
  const ml = $("#ms-login"); if (ml) ml.onclick = () => needLogin();
  $$("[data-ms]").forEach((b) => b.onclick = () => {
    if (!S.user) { needLogin(); return; }
    S.pathTarget = { type: "milestone", id: +b.dataset.ms };
    location.hash = "#/path";
  });
}

/* ---------------- 岗位 ---------------- */
async function viewJobs() {
  const d = await api("/api/jobs");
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
      </div>
    </div>`).join("");
  layout("jobs", `
    <div class="section-head" style="margin-top:0"><div><h2>岗位匹配</h2>
      <p>按能力要求算匹配度；登录后自动按你的能力排序</p></div>
      ${S.user ? `<span class="tag red">匹配 ≥70% 共 ${d.stats.match70} 个</span>` : `<button class="btn sm solid" id="jb-login">登录查看匹配度</button>`}</div>
    <div class="card tight" style="margin-bottom:16px">
      <div class="row" style="flex-wrap:wrap">
        <span class="small muted">城市</span>
        ${d.cities.map((c) => `<button class="btn sm" data-city="${esc(c)}">${esc(c)}</button>`).join("")}
      </div>
    </div>
    <div class="grid" style="gap:12px">${cards || '<div class="empty">暂无岗位</div>'}</div>
  `);
  const jl = $("#jb-login"); if (jl) jl.onclick = () => needLogin();
  $$("[data-city]").forEach((b) => b.onclick = async () => {
    const q = await api("/api/jobs?city=" + encodeURIComponent(b.dataset.city));
    toast("该城市有 " + q.stats.total + " 个岗位，滚动查看");
  });
  $$("[data-job]").forEach((el) => el.onclick = () => jobModal(+el.dataset.job));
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
              <span class="small"><span class="mono tiny muted">${esc(r.code)}</span> ${esc(r.title)}</span>
              <span class="row" style="gap:8px">
                <span class="tiny muted">${S.user ? r.have + "/" + r.required : "要求 " + r.required}</span>
                <span class="tag ${r.status === "已具备" ? "green" : "line"}">${S.user ? esc(r.status) : "—"}</span>
              </span>
            </div>
            <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px">
              <span class="tiny muted" style="width:30px">课程</span>
              ${r.courses.length ? r.courses.map((c) => `
                <button class="btn sm" data-req-course="${c.id}">${esc(c.emoji)} ${esc(c.title)} · +${c.weight}</button>`).join("")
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
            <span class="small">${esc(g.emoji)} ${esc(g.title)}</span>
            <button class="btn sm" data-gap="${g.course_id}">去看</button></div>`).join("")}</div>` : ""}
      <div class="between" style="margin-top:16px">
        <button class="btn ghost sm" data-close>关闭</button>
        <div class="row">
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
  const d = await api("/api/resources" + (params.toString() ? "?" + params : ""));
  const cards = d.items.map((r) => `
    <div class="card tight" style="display:flex;flex-direction:column;gap:8px">
      <div class="between"><span class="tag red">${esc(r.provider)}</span>
        <span class="tiny muted">${esc(r.kind_label)} · ${esc(r.level)}</span></div>
      <b style="font-size:14.5px;line-height:1.45">${esc(r.title)}</b>
      <div class="tiny muted">${esc(r.note || "")}</div>
      <div class="between" style="margin-top:auto">
        <span class="tiny mono muted">${esc(r.competency ? r.competency.code : "")}</span>
        <a class="btn sm" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">打开</a>
      </div>
    </div>`).join("");
  layout("resources", `
    <div class="section-head" style="margin-top:0"><div><h2>学习资源</h2>
      <p>${d.total} 条资源，按能力项挂载：语法速查、官方文档、开源仓库、体系课程</p></div></div>
    <div class="card tight" style="margin-bottom:16px">
      <div class="row" style="flex-wrap:wrap;gap:6px">
        <span class="small muted">类型</span>
        <button class="btn sm ${!f.kind ? "solid" : ""}" data-kind="">全部</button>
        ${d.kinds.map((k) => `<button class="btn sm ${f.kind === k.code ? "solid" : ""}" data-kind="${esc(k.code)}">${esc(k.label)} ${k.count}</button>`).join("")}
        <div class="grow"></div>
        <select class="select" id="r-provider" style="width:150px">
          <option value="">全部来源</option>
          ${d.providers.map((p) => `<option ${f.provider === p.name ? "selected" : ""}>${esc(p.name)}（${p.count}）</option>`).join("")}
        </select>
      </div>
    </div>
    <div class="grid g3">${cards || '<div class="empty">没有匹配资源</div>'}</div>
    <p class="small muted" style="margin-top:16px">外部资源仅作学习参考，版本与内容以来源网站为准；社区内容请注意甄别时效性。</p>
  `);
  $$("[data-kind]").forEach((b) => b.onclick = () => { S.resFilter.kind = b.dataset.kind; render(); });
  $("#r-provider").onchange = (e) => { S.resFilter.provider = e.target.value; render(); };
}

/* ---------------- 工作台（需登录） ---------------- */
async function viewWorkbench() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后查看你的能力档案</h3>
      <p>工作台会显示能力雷达、最近的里程碑、岗位匹配和下一步建议</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const d = await api("/api/workbench");
  const st = d.stats;
  const nm = d.nearest_milestone;
  layout("", `
    <div class="between" style="margin-bottom:18px">
      <div><h2 style="margin:0;font-size:22px">${esc(S.user.name)} 的能力工作台</h2>
        <p class="muted small" style="margin:4px 0 0">${esc(S.user.school || "")} ${esc(S.user.major || "")} · 平均 ${st.avg_score} 分</p></div>
      <div class="row"><a class="btn" href="#/competencies">能力地图</a>
        <a class="btn solid" href="#/path">规划路径</a></div>
    </div>
    <div class="grid g4">
      <div class="stat"><b>${st.avg_score}</b><span>能力平均分</span></div>
      <div class="stat"><b>${st.strong}</b><span>熟练及以上</span></div>
      <div class="stat"><b>${st.finished_courses}</b><span>已完成课程</span></div>
      <div class="stat"><b>${st.badges}</b><span>里程碑徽章</span></div>
    </div>

    <div class="grid" style="grid-template-columns:1fr 1fr;align-items:start;margin-top:18px">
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
          <button class="btn sm" data-go-evidence>证据中心${d.certificates_pending ? `（${d.certificates_pending} 待审）` : ""}</button>
          <a class="btn sm" href="#/path">生成/更新路径</a>
        </div>
      </div>
    </div>

    <div class="grid" style="grid-template-columns:400px 1fr;align-items:start;margin-top:18px">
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
          <div class="between"><div><span class="tag red">最近的里程碑</span>
            <h3 style="margin:6px 0 2px;font-size:16px">${esc(nm.emoji)} ${esc(nm.title)}</h3>
            <div class="small muted">${esc(nm.description || "")}</div></div>
            <b style="font-size:22px">${nm.progress}%</b></div>
          <div class="bar" style="margin-top:10px"><i style="width:${nm.progress}%"></i></div>
          <div class="row" style="margin-top:8px;flex-wrap:wrap">
            ${nm.requirements.map((r) => `<span class="tag ${r.met ? "red" : "line"}">${esc(r.code)} ${r.have}/${r.required}</span>`).join("")}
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
      <div class="section-head"><div><h2>下一步建议</h2><p>按可提升的能力缺口排序</p></div></div>
      <div class="timeline">
        ${d.next_actions.map((a) => `
          <div class="tl-item"><div class="tl-card">
            <div class="between"><span class="tl-title">${esc(a.emoji)} ${esc(a.title)}</span>
              <span class="tag line">${a.hours} 小时</span></div>
            <div class="tl-meta">${esc(a.reason)}</div>
            <button class="btn sm" style="margin-top:8px" data-course="${a.course_id}">查看课程</button>
          </div></div>`).join("") || '<div class="empty">已完成全部课程？去资源页扩展</div>'}
      </div>
    </div>
  `);
  $$("[data-course]").forEach((b) => b.onclick = () => { location.hash = "#/course/" + b.dataset.course; });
  $$("[data-go-evidence]").forEach((b) => b.onclick = () => { location.hash = "#/evidence"; });
}

/* ---------------- 路径（需登录） ---------------- */
async function viewPath() {
  if (!S.user) {
    layout("", `<div class="login-tip"><h3>登录后生成学习路径</h3>
      <p>输入目标岗位或里程碑，系统按能力缺口排课、排周次</p>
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
  const options = [
    ...jobs.items.map((j) => `<option value="job:${j.id}" ${cur.type === "job" && cur.id === j.id ? "selected" : ""}>岗位 · ${esc(j.title)}</option>`),
    ...ms.items.map((m) => `<option value="milestone:${m.id}" ${cur.type === "milestone" && cur.id === m.id ? "selected" : ""}>里程碑 · ${esc(m.title)}</option>`),
  ].join("");
  layout("", `
    <div class="section-head" style="margin-top:0"><div><h2>我的学习路径</h2>
      <p>目标 + 每周投入 → 缺口 → 选课 → 周次</p></div></div>
    <div class="card" style="margin-bottom:16px">
      <div class="row" style="margin-bottom:12px">
        <button class="btn sm ${mode === "single" ? "solid" : ""}" data-mode="single">单目标（岗位/里程碑）</button>
        <button class="btn sm ${mode === "combo" ? "solid" : ""}" data-mode="combo">组合路径（主学科 + 辅学科）</button>
      </div>
      <div class="grid g3" style="align-items:end;${mode === "combo" ? "display:none" : ""}" id="single-box">
        <div class="field"><label>目标</label><select class="select" id="p-target">${options}</select></div>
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
    const [type, id] = $("#p-target").value.split(":");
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
            <div class="between small"><b>${esc(g.code)}</b>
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
              <div class="between"><span class="tl-title">${esc(st.step_type === "milestone" ? "里程碑检查点" : "课程 #" + st.ref_id)}</span>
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
    layout("community", `<div class="login-tip"><h3>登录后加入知识圈</h3>
      <p>可以自己建话题、发帖、评论；不登录只能看公开内容</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  const [d, comps] = await Promise.all([
    api("/api/community/topics"), api("/api/competencies"),
  ]);
  const cards = d.items.map((t) => `
    <div class="topic" data-topic="${t.id}">
      <div class="head"><span class="em">${esc(t.emoji)}</span>
        <div><h3>${esc(t.title)}</h3>
          <div class="tiny muted">圈主 ${esc(t.owner)}${t.competency ? " ｜ " + esc(t.competency.code) : ""}</div></div>
        <div class="grow"></div>
        <button class="btn sm ${t.joined ? "ghost" : ""}" data-join="${t.id}">${t.joined ? "已加入" : "加入"}</button>
      </div>
      <div class="desc">${esc(t.description || "")}</div>
      <div class="foot"><span>${t.members} 成员 · ${t.posts} 帖</span>
        <span>${t.tags.slice(0, 3).map((x) => "#" + esc(x)).join(" ")}</span></div>
    </div>`).join("");
  layout("community", `
    <div class="section-head" style="margin-top:0"><div><h2>知识圈</h2>
      <p>任何人都可以创建自己的话题；加入后发帖、评论，帖子可关联能力项</p></div>
      <span class="tag red">${d.total} 个话题</span></div>
    <div class="grid" style="grid-template-columns:1fr 340px;align-items:start">
      <div class="topic-grid">${cards || '<div class="empty">还没有话题，来创建第一个</div>'}</div>
      <div class="card">
        <b>创建我的话题</b>
        <div class="col" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <div class="row" style="gap:8px">
            <input class="input" id="tp-emoji" value="💡" style="width:64px;text-align:center">
            <input class="input" id="tp-title" placeholder="话题标题，如：鸿蒙上架踩坑">
          </div>
          <textarea class="textarea" id="tp-desc" placeholder="一句话介绍这个圈子（可选）"></textarea>
          <select class="select" id="tp-comp">
            <option value="">关联能力项（可选）</option>
            ${comps.items.map((i) => `<option value="${esc(i.code)}">${esc(i.code)} ${esc(i.title)}</option>`).join("")}
          </select>
          <input class="input" id="tp-tags" placeholder="标签，逗号分隔（可选）">
          <button class="btn solid" id="tp-create">创建话题</button>
          <div class="tiny muted">创建后你自动成为圈主，可邀请同学加入。</div>
        </div>
      </div>
    </div>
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
  $("#tp-create").onclick = async () => {
    try {
      const r = await api("/api/community/topics", { method: "POST", body: {
        title: $("#tp-title").value.trim(), description: $("#tp-desc").value.trim(),
        emoji: $("#tp-emoji").value.trim() || "💡",
        competency_code: $("#tp-comp").value, tags: $("#tp-tags").value.trim() } });
      toast("话题已创建"); location.hash = "#/topic/" + r.id;
    } catch (e) { toast(e.message, true); }
  };
}

async function viewTopic(id) {
  if (!S.user) { needLogin(); return; }
  const d = await api("/api/community/topics/" + id);
  const t = d.topic;
  const comps = await api("/api/competencies");
  layout("community", `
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
      <p class="small" style="color:var(--ink-2);margin:8px 0 0">${esc(t.description || "")}</p>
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
        <button class="btn solid" id="ps-submit">发布</button>
      </div>
    </div>` : `<div class="card" style="margin-bottom:16px"><div class="small muted">加入话题后可以发帖与评论。</div></div>`}
    <div class="card">
      <div class="between"><b>帖子</b><span class="tiny muted">最新在前</span></div>
      ${d.posts.map((p) => `
        <div class="post">
          <div class="who">${esc(p.author)} · ${esc(p.created_at)}${p.competency ? " · " + esc(p.competency) : ""}</div>
          <div class="body">${esc(p.content)}</div>
          ${p.comments.map((c) => `<div class="cmt"><b>${esc(c.author)}</b>：${esc(c.content)}</div>`).join("")}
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
      await api(`/api/community/topics/${id}/posts`, { method: "POST", body: {
        content: $("#ps-content").value.trim(), competency_code: $("#ps-comp").value } });
      toast("已发布"); render();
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

/* ---------------- 入门引导：起点 + 学科 ---------------- */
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
        ${d.levels.map((l) => `<div class="opt-card ${l.code === level ? "on" : ""}" data-lv="${l.code}">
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
    $$("[data-lv]", mask).forEach((x) => x.classList.toggle("on", x === b));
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

/* ---------------- 项目实战 ---------------- */
async function viewProjects(id) {
  if (id) return viewProjectDetail(id);
  const d = await api("/api/projects");
  layout("projects", `
    <div class="section-head" style="margin-top:0"><div><h2>项目实战</h2>
      <p>一个项目整合多个能力项：交付物通过教师审核后，直接变成能力证据和积分</p></div>
      <span class="tag red">${d.total} 个项目</span></div>
    <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(340px,1fr))">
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
  layout("projects", `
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
        <span class="tiny muted">${approved ? "全部通过，项目已生成能力证据" : "逐项提交，教师逐项审核"}</span></div>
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
async function viewBattle(code) {
  if (!S.user) {
    layout("battle", `<div class="login-tip"><h3>登录后开始刷题 / PK</h3>
      <p>随机抽题、限时作答；和同学同题对战，比分数也比速度</p>
      <button class="btn solid" id="tip-login">登录 / 注册</button></div>`);
    $("#tip-login").onclick = () => needLogin();
    return;
  }
  if (code) return battleRoom(code);
  const hist = await api("/api/battle/history");
  layout("battle", `
    <div class="section-head" style="margin-top:0"><div><h2>刷题 · 好友 PK</h2>
      <p>从 26 道随堂题里随机抽题；PK 同题同顺序，分数相同比用时</p></div>
      <span class="tag red">参与 +10 分 · 获胜 +15 分</span></div>
    <div class="grid" style="grid-template-columns:1fr 1fr;align-items:start">
      <div class="card">
        <b>快速刷题</b>
        <div class="tiny muted">选范围，随机抽题，做完立刻出分</div>
        <div class="col" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <select class="select" id="bt-topic">
            <option value="all">综合（全部学科）</option>
            ${["软件", "AI", "硬件", "系统云"].map((x) => `<option value="disc:${x}">${x}</option>`).join("")}
          </select>
          <div class="row" style="gap:6px">
            <span class="small muted">题量</span>
            <button class="btn sm solid" data-count="5">5 题</button>
            <button class="btn sm" data-count="10">10 题</button>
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
          <div class="row" style="gap:6px">
            <span class="small muted">题量</span>
            <button class="btn sm solid" data-pcount="5">5 题</button>
            <button class="btn sm" data-pcount="10">10 题</button>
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
          <div class="row"><input class="input" id="pk-code" placeholder="输入邀请码加入" style="max-width:220px">
            <button class="btn" id="pk-join">加入</button></div>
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
  let soloCount = 5, pkCount = 5;
  $$("[data-count]").forEach((b) => b.onclick = () => {
    soloCount = +b.dataset.count;
    $$("[data-count]").forEach((x) => x.classList.toggle("solid", x === b));
  });
  $$("[data-pcount]").forEach((b) => b.onclick = () => {
    pkCount = +b.dataset.pcount;
    $$("[data-pcount]").forEach((x) => x.classList.toggle("solid", x === b));
  });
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
  $("#bt-start").onclick = () => start(soloCount);
  $("#pk-create").onclick = async () => {
    const t = parse($("#pk-topic").value);
    try {
      const r = await api("/api/battle/rooms", { method: "POST", body: {
        topic_kind: t.kind, topic_ref: t.ref, count: pkCount,
        time_limit: +$("#pk-time").value || 0 } });
      toast("房间已创建，邀请码 " + r.code);
      location.hash = "#/battle/" + r.code;
    } catch (e) { toast(e.message, true); }
  };
  $("#pk-join").onclick = () => {
    const c = $("#pk-code").value.trim().toUpperCase();
    if (c) location.hash = "#/battle/" + c;
  };
}

async function battleRoom(code) {
  if (window.__battleTimer) { clearInterval(window.__battleTimer); window.__battleTimer = null; }
  const d = await api("/api/battle/rooms/" + code);
  const me = d.me;
  const joined = !!me;
  const started = Date.now();
  const result = (S.battleResult && S.battleResult.room.code === code) ? S.battleResult : null;

  let body = "";
  if (!joined) {
    body = `<div class="card"><b>${esc(d.topic)}</b>
      <p class="small muted">${d.count} 道题 · 已有 ${d.players.length} 人加入</p>
      <button class="btn solid" id="bt-join">加入这场 PK</button></div>`;
  } else if (me.done) {
    const rank = result ? result.rank : d.players.slice().sort((a, b) => b.score - a.score || a.seconds - b.seconds)
      .map((p) => ({ name: p.name, score: p.score, seconds: p.seconds }));
    body = `<div class="card">
      <div class="between"><b>本场结果</b><span class="tag red">${esc(d.topic)} · ${d.code}</span></div>
      <div class="grid g3" style="margin:14px 0">
        <div class="stat"><b>${me.score}/${me.total}</b><span>我的得分</span></div>
        <div class="stat"><b>${me.seconds}s</b><span>用时</span></div>
        <div class="stat"><b>${d.status === "done" ? "已结束" : "等待对手"}</b><span>状态</span></div>
      </div>
      ${rank.map((p, i) => `<div class="between small" style="padding:8px 0;border-bottom:1px solid #f2f2f2">
        <span>${["🥇", "🥈", "🥉"][i] || i + 1} ${esc(p.name)}</span>
        <span>${p.score}/${d.count} 题 · 正确率 ${p.pct ?? Math.round(p.score / Math.max(1, d.count) * 100)}% · ${p.seconds}s</span></div>`).join("")}
      ${result ? result.details.map((x, i) => `<div class="quiz-explain">第 ${i + 1} 题
        ${x.correct ? "✅ 答对" : "❌ 答错，正确答案 " + "ABCD"[x.answer]}：${esc(x.explanation || "")}</div>`).join("") : ""}
      <div class="row" style="margin-top:12px;justify-content:flex-end">
        <a class="btn" href="#/battle">再来一局</a>
        ${d.status !== "done" ? '<span class="small muted" style="align-self:center">对手交卷后自动刷新…</span>' : ""}
      </div>
    </div>`;
  } else {
    body = `<div class="card">
      <div class="between"><b>${esc(d.topic)}</b>
        <span class="row" style="gap:8px">
          <span class="tag ${d.time_limit ? "red" : "line"}">${d.time_limit ? "限时 " + d.time_limit + " 分钟" : "不限时"}</span>
          <span class="tag red" id="bt-timer">${d.time_limit ? "" : "计时中"}</span>
        </span></div>
      <div class="small muted" style="margin:6px 0 10px">共 ${d.count} 题 · 交卷后出分；到点会自动交卷</div>
      ${d.questions.map((q, qi) => `
        <div class="quiz-q">
          <div class="stem">${qi + 1}. ${esc(q.stem)}</div>
          ${q.options.map((op, oi) => `
            <label class="quiz-opt"><input type="radio" name="q${q.id}" value="${oi}">
              <span>${String.fromCharCode(65 + oi)}. ${esc(op)}</span></label>`).join("")}
        </div>`).join("")}
      <div class="row" style="justify-content:flex-end;margin-top:10px">
        <button class="btn solid" id="bt-submit">交卷</button>
        <button class="btn ghost" id="bt-refresh">刷新对手状态</button>
      </div>
    </div>`;
  }
  layout("battle", `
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
  const rf = $("#bt-refresh");
  if (rf) rf.onclick = () => render();
  const submit = async () => {
    const answers = {};
    d.questions.forEach((q) => {
      const sel = document.querySelector(`input[name="q${q.id}"]:checked`);
      if (sel) answers[String(q.id)] = +sel.value;
    });
    try {
      const r = await api(`/api/battle/rooms/${code}/submit`, { method: "POST", body: {
        answers, seconds: Math.round((Date.now() - started) / 1000) } });
      S.battleResult = r;
      toast(`得分 ${r.score}/${r.total} · +${r.points_gained} 积分${r.winner === S.user.id ? " 🏆 获胜" : ""}`);
      render();
    } catch (e) { toast(e.message, true); }
  };
  if ($("#bt-submit")) $("#bt-submit").onclick = submit;
  if (!me || !me.done) {
    if (window.__battleTimer2) { clearInterval(window.__battleTimer2); window.__battleTimer2 = null; }
    if (d.time_limit) {
      const end = started + d.time_limit * 60000;
      const tick = () => {
        const left = Math.max(0, end - Date.now());
        const el = $("#bt-timer");
        if (el) el.textContent = Math.floor(left / 60000) + ":" + String(Math.floor((left % 60000) / 1000)).padStart(2, "0");
        if (left <= 0) {
          clearInterval(window.__battleTimer2);
          window.__battleTimer2 = null;
          toast("时间到，自动交卷");
          submit();
        }
      };
      tick();
      window.__battleTimer2 = setInterval(tick, 1000);
    }
  }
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
          ${opt.levels.map((l) => `<div class="opt-card ${st.level === l.code ? "on" : ""}" data-lv="${l.code}">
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
      <div class="modal">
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
    $$("[data-close]", mask).forEach((b) => b.onclick = close);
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
        close();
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
  layout("profile", `
    <div class="between" style="margin-bottom:14px;flex-wrap:wrap;gap:10px">
      <div><h2 style="margin:0;font-size:22px">学习目标</h2>
        <p class="muted small" style="margin:4px 0 0">目标 → 路径 → 每次学习都有反馈；坚持比用力更重要</p></div>
      <div class="row">
        <button class="btn" id="gl-edit">修改目标</button>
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
      <div class="stat"><b>${g.badges}</b><span>里程碑徽章</span></div>
    </div>

    <div class="grid" style="grid-template-columns:1.2fr 1fr;align-items:start;margin-bottom:16px">
      <div class="card">
        <div class="between"><b>本周学习</b><span class="tiny muted">目标 ${d.weekly_target} 分钟</span></div>
        <div class="row" style="align-items:flex-end;gap:10px;margin-top:14px;height:110px">
          ${d.week.map((x) => `
            <div style="flex:1;text-align:center">
              <div style="height:${Math.max(4, Math.round(x.minutes / maxWeek * 80))}px;background:${x.minutes ? "var(--red)" : "#eee"};border-radius:4px 4px 0 0;margin:0 auto;width:60%"></div>
              <div class="tiny muted" style="margin-top:6px">${x.date.slice(5)}</div>
              <div class="tiny" style="color:var(--ink-2)">${x.minutes}</div>
            </div>`).join("")}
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

    <div class="grid" style="grid-template-columns:1fr 1fr;align-items:start">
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
        <div class="between"><b>学科画像</b><a class="small" href="#/profile">完整档案 →</a></div>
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
    <div class="section-head" style="margin-top:0"><div><h2>证据中心</h2>
      <p>证书、作品、报告都可以作为能力证据，教师审核后计入能力分</p></div>
      <a class="btn sm" href="#/profile">查看能力档案</a></div>
    <div class="grid" style="grid-template-columns:1fr 380px;align-items:start">
      <div class="col" style="display:flex;flex-direction:column;gap:14px">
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
              </div>`).join("") || '<div class="empty">还没有提交过证据</div>'}
          </div>
        </div>
        <div class="card">
          <div class="between"><b>我的证据明细</b><span class="tiny muted">${exp.evidences.length} 条</span></div>
          <div style="margin-top:8px">
            ${exp.evidences.map((e) => `
              <div class="between small" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
                <span>${esc(e.competency_code)} ${esc(e.competency)} <span class="muted">· ${esc(e.source)}</span></span>
                <span class="tag red">+${e.weight}</span>
              </div>`).join("") || '<div class="empty">暂无证据</div>'}
          </div>
        </div>
      </div>
      <div class="card">
        <b>提交新证据</b>
        <div class="col" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <select class="select" id="cv-comp">
            ${comps.items.map((i) => `<option value="${esc(i.code)}">${esc(i.code)} ${esc(i.title)}</option>`).join("")}
          </select>
          <input class="input" id="cv-title" placeholder="证据标题，如：HCIA 证书 / 迁移项目仓库">
          <input class="input" id="cv-url" placeholder="链接（https://...，可选）">
          <div class="grid g2" style="gap:8px">
            <select class="select" id="cv-kind">
              <option value="cert">证书</option><option value="project">作品</option><option value="paper">报告</option>
            </select>
            <input class="input" id="cv-weight" type="number" value="15" min="5" max="30" placeholder="分值 5-30">
          </div>
          <textarea class="textarea" id="cv-note" placeholder="一句话说明（可选）"></textarea>
          <button class="btn solid" id="cv-submit">提交审核</button>
          <div class="tiny muted">审核通过后按分值计入对应能力；同一份证据只算一次。</div>
        </div>
      </div>
    </div>
  `);
  $("#cv-submit").onclick = async () => {
    try {
      await api("/api/certificates", { method: "POST", body: {
        competency_code: $("#cv-comp").value,
        title: $("#cv-title").value.trim(),
        url: $("#cv-url").value.trim(),
        kind: $("#cv-kind").value,
        weight: +$("#cv-weight").value || 15,
        note: $("#cv-note").value.trim() } });
      toast("已提交，等待教师审核"); render();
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
        <p class="muted small" style="margin:4px 0 0">用于求职/答辩：能力证据、里程碑与岗位匹配一页讲清</p></div>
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

      <h2>学科画像</h2>
      <table><thead><tr><th>学科</th><th>平均分</th><th>熟练项</th><th>覆盖率</th></tr></thead><tbody>
        ${exp.disciplines.map((x) => `<tr><td>${esc(x.discipline)}</td><td>${x.avg}</td>
          <td>${x.strong}</td><td>${x.coverage}%</td></tr>`).join("")}
      </tbody></table>

      <h2>能力明细（26 项）</h2>
      <table><thead><tr><th>编码</th><th>能力项</th><th>学科</th><th>分数</th></tr></thead><tbody>
        ${exp.competencies.map((c) => `<tr><td>${esc(c.code)}</td><td>${esc(c.title)}</td>
          <td>${esc(c.discipline)}</td><td>${c.score}</td></tr>`).join("")}
      </tbody></table>

      <h2>已达成里程碑</h2>
      ${exp.milestones.length ? `<table><thead><tr><th>里程碑</th><th>达成时间</th></tr></thead><tbody>
        ${exp.badges.map((b) => `<tr><td>${esc(b.title)}</td><td>${esc(b.issued_at)}</td></tr>`).join("")}
      </tbody></table>` : '<p class="small muted">暂未达成，可在里程碑页生成达标路径。</p>'}

      <h2>完成课程</h2>
      <p class="small">${exp.courses.map((c) => esc(c.title)).join("、") || "暂无"}</p>

      <h2>证据摘要（${exp.evidences.length} 条）</h2>
      <table><thead><tr><th>能力项</th><th>来源</th><th>分值</th></tr></thead><tbody>
        ${exp.evidences.slice(0, 15).map((e) => `<tr><td>${esc(e.competency_code)}</td>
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


window.addEventListener("hashchange", render);
(async function boot() {
  $("#app").innerHTML = '<div class="empty" style="padding-top:80px">加载中…</div>';
  if (!location.hash) location.hash = "#/home";
  else await render();
})();
