/* ============================================================
 * 鲲鹏创新人才培养平台 v2 · 教学端
 * 概览 / 课程-能力映射 / 学员能力看板 / 投递
 * ============================================================ */
const A = { token: localStorage.getItem("kp_token") || "", user: null, route: "" };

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
  if (A.token) headers.Authorization = "Bearer " + A.token;
  const resp = await fetch(path, { method, headers,
    body: body === undefined ? undefined : JSON.stringify(body) });
  let data = null;
  try { data = await resp.json(); } catch (e) { /* 非 JSON */ }
  if (!resp.ok) {
    const detail = data && (data.detail || data.message);
    const msg = typeof detail === "string" ? detail
      : Array.isArray(detail) ? "输入不合法，请检查账号与密码"
        : ("请求失败 " + resp.status);
    const err = new Error(msg);
    err.status = resp.status;
    if (resp.status === 401) {
      A.token = "";
      localStorage.removeItem("kp_token");
    }
    throw err;
  }
  return data;
}

function gate(expired, message) {
  $("#admin").innerHTML = `
  <div style="min-height:100vh;display:grid;place-items:center;background:
       radial-gradient(700px 380px at 80% 0%, rgba(18,135,108,.18), transparent 60%), var(--paper)">
    <div class="card" style="width:380px">
      <div class="row" style="gap:10px;margin-bottom:16px">
        <span class="mark" style="width:32px;height:32px;border-radius:9px;background:linear-gradient(140deg,#0f5c4a,#12876c);
              color:#fff;display:grid;place-items:center;font-weight:800">K</span>
        <div><b>教学端</b><div class="tiny muted">鲲鹏创新人才培养平台</div></div>
      </div>
      ${expired ? '<div class="tag amber" style="margin-bottom:10px">登录已过期，请重新登录</div>' : ""}
      <div class="field" style="margin-bottom:10px"><label>账号</label>
        <input class="input" id="g-u" value="" placeholder="teacher01" autocomplete="username"></div>
      <div class="field" style="margin-bottom:8px"><label>密码</label>
        <input class="input" id="g-p" type="password" value="" placeholder="Teacher@2026" autocomplete="current-password"></div>
      <div id="g-err" class="small" style="color:var(--danger);min-height:18px;margin-bottom:8px">${esc(message || "")}</div>
      <button class="btn solid" style="width:100%" id="g-go">进入教学端</button>
      <div class="row" style="gap:6px;margin-top:10px">
        <button class="btn sm ghost" id="g-fill-t">填入讲师账号</button>
        <button class="btn sm ghost" id="g-fill-a">填入管理员账号</button>
      </div>
      <p class="tiny muted" style="margin:10px 0 0">teacher01 / Teacher@2026 ｜ admin / Admin@2026</p>
    </div>
  </div>`;

  const showErr = (msg) => {
    const box = $("#g-err");
    if (box) box.textContent = msg || "";
  };
  const go = async () => {
    const u = $("#g-u").value.trim();
    const p = $("#g-p").value;
    if (!u || !p) { showErr("请填写账号和密码"); return; }
    const btn = $("#g-go");
    btn.disabled = true;
    btn.textContent = "登录中…";
    showErr("");
    try {
      const d = await api("/api/auth/login", { method: "POST",
        body: { username: u, password: p } });
      if (d.user.role === "student") {
        showErr("该账号是学生账号，请从学习端登录");
        btn.disabled = false; btn.textContent = "进入教学端";
        return;
      }
      A.token = d.access_token; A.user = d.user;
      localStorage.setItem("kp_token", A.token);
      layout();
    } catch (e) {
      showErr(e.status === 401 ? "账号或密码错误（演示密码区分大小写）" : (e.message || "登录失败"));
      btn.disabled = false; btn.textContent = "进入教学端";
    }
  };
  $("#g-go").onclick = go;
  ["#g-u", "#g-p"].forEach((s) => $(s).addEventListener("keydown", (e) => {
    if (e.key === "Enter") go();
  }));
  $("#g-fill-t").onclick = () => { $("#g-u").value = "teacher01"; $("#g-p").value = "Teacher@2026"; showErr(""); };
  $("#g-fill-a").onclick = () => { $("#g-u").value = "admin"; $("#g-p").value = "Admin@2026"; showErr(""); };
}

const NAV = {
  overview: ["概览", "◈"],
  tasks: ["任务", "▣"],
  classes: ["班级管理", "▦"],
  talent: ["人才筛选", "♟"],
  courses: ["课程管理", "▦"],
  enterprise: ["企业需求", "◍"],
  mapping: ["能力映射", "◎"],
  resources: ["学习资源", "▥"],
  certs: ["证书审核", "✓"],
  projects: ["项目审核", "▣"],
  upload: ["课程投稿", "↑"],
  students: ["学员看板", "▤"],
  learncourses: ["提升课程", "◈"],
  screening: ["AI 初筛", "◬"],
  hireiv: ["AI 面试发布", "◎"],
  apps: ["投递管理", "◇"],
};

function uploadTabs(active) {
  const items = [["course", "课程", "#/upload"], ["tasks", "学习任务", "#/upload/tasks"], ["videos", "视频", "#/upload/videos"]];
  return `<div class="growth-tabs" style="margin:0">${items.map(([k, label, href]) =>
    `<a class="btn sm ${k === active ? "solid" : ""}" href="${href}">${label}</a>`).join("")}</div>`;
}

function layout() {
  const role = A.user.role;
  document.title = (role === "teacher" ? "教学端" : role === "hr" ? "招聘端" : "管理后台") + " · 鲲鹏创新人才培养平台";
  const items = role === "teacher"
    ? ["overview", "classes", "upload"]
    : role === "hr"
      ? ["overview", "talent", "enterprise", "learncourses", "hireiv", "apps"]
      : ["overview", "talent", "classes", "courses", "enterprise", "students", "projects", "upload", "resources", "apps"];
  $("#admin").innerHTML = `
  <div class="shell">
    <aside class="rail">
      <div class="brand"><span class="mark">K</span>
        <div><b>${role === "teacher" ? "教学端" : role === "hr" ? "招聘端" : "管理后台"}</b><span>鲲鹏创新人才</span></div></div>
      <nav>${items.map((k) => `<a href="#/${k}" data-nav="${k}"><span class="ic">${NAV[k][1]}</span>${NAV[k][0]}</a>`).join("")}</nav>
      <div class="rail-foot">
        <div>${esc(A.user.name)} · ${role === "admin" ? "管理员" : role === "teacher" ? "讲师" : "招聘方"}</div>
        <div style="margin-top:6px"><a href="/">← 学习端</a> · <a href="#" id="exit">退出</a></div>
      </div>
    </aside>
    <main class="main" id="main"></main>
  </div>`;
  $("#exit").onclick = (e) => {
    e.preventDefault();
    A.token = ""; localStorage.removeItem("kp_token");
    window.location.href = "/";
  };
  if (!location.hash) {
    const def = role === "teacher" ? "upload" : role === "hr" ? "enterprise" : "overview";
    location.hash = "#/" + def;
  }
  route();
}

function route() {
  const clean = location.hash.replace(/^#\/?/, "").split("?")[0];
  const head = (clean || "overview").split("/")[0];
  A.route = head;
  $$(".rail a[data-nav]").forEach((a) => a.classList.toggle("on", a.dataset.nav === head));
  const fn = { overview: viewOverview, talent: viewHire, courses: viewCourseReview,
               tasks: viewTasks, classes: viewClasses, checkin: viewCheckinAdmin, assignments: viewAssignments, enterprise: viewEnterprise, mapping: viewMapping,
               resources: viewResourcesAdmin, certs: viewCertsAdmin,
               projects: viewProjectReviews, upload: viewCourseSubmit,
               students: viewStudents, learncourses: viewHireCourses, screening: () => { location.hash = "#/hireiv"; }, hardware: viewHardwareAdmin, hireiv: viewHireInterviews, apps: viewApps }[head] || viewOverview;
  Promise.resolve(fn()).catch((e) => {
    if (e.status === 401) { A.user = null; gate(true); return; }
    const main = $("#main");
    if (main) {
      main.innerHTML = `<div class="empty"><span class="ico">⚠</span>${esc(e.message)}</div>`;
    }
  });
}

/* ---------- 概览 ---------- */
async function viewOverview() {
  if (A.user && A.user.role === "hr") return viewHrOverview();
  const d = await api("/api/admin/overview");
  const k = d.kpi;
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>教学概览</h1>
      <p>班级、学员、作业提交一眼看清；从班级进入可看具体学员进度</p></div></div>
    <div class="stats" style="margin-top:0">
      <div class="stat"><b>${k.classes}</b><span>我的班级</span></div>
      <div class="stat"><b>${k.students}</b><span>班级学员</span></div>
      <div class="stat"><b>${k.courses}</b><span>我的课程${k.pending ? "（待审 " + k.pending + "）" : ""}</span></div>
      <div class="stat"><b>${k.checkins_today}</b><span>今日签到</span></div>
    </div>
    <div class="grid g2" style="margin-top:18px;align-items:start">
      <div class="card">
        <div class="between"><b>班级概览</b><a class="small" href="#/classes">全部 →</a></div>
        <div style="margin-top:8px">
          ${d.classes.map((c) => `
            <a href="#/classes/${c.id}" style="display:block;color:inherit;padding:9px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="small">${esc(c.name)}</b>
                <span class="tag ${c.kind_label === "社会学生" ? "green" : "line"}">${esc(c.kind_label)}</span></div>
              <div class="tiny muted">${c.members} 名学员 · ${esc(c.course || "未绑定课程")} · 今日签到 ${c.checkins}</div>
              <div class="mini-bar" style="margin-top:5px"><i style="width:${c.progress}%"></i></div>
            </a>`).join("") || '<div class="empty">还没有班级，去课程投稿发布课程时创建</div>'}
        </div>
      </div>
      <div class="card">
        <div class="between"><b>最近作业提交</b><span class="tiny muted">${d.submissions.length} 条</span></div>
        <div style="margin-top:8px">
          ${d.submissions.map((s) => `
            <div style="padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="small">${esc(s.student)}</b>
                <span class="tiny muted">${esc(s.time)}</span></div>
              <div class="tiny muted">${esc(s.task)}${s.class ? " · " + esc(s.class) : ""}</div>
            </div>`).join("") || '<div class="empty">还没有学生提交作业</div>'}
        </div>
      </div>
    </div>`;
}



async function viewHrOverview() {
  const d = await api("/api/admin/hr-overview");
  const k = d.stats;
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>招聘概览</h1>
      <p>岗位、投递、面试与录用一眼看清；点岗位看需求，点投递看候选人契合度</p></div>
      <a class="btn solid" href="#/enterprise">＋ 发布岗位需求</a></div>
    <div class="stats" style="margin-top:0">
      <div class="stat"><b>${k.jobs}</b><span>岗位需求（在招 ${k.open}）</span></div>
      <div class="stat"><b>${k.applications}</b><span>收到投递</span></div>
      <div class="stat"><b>${k.interviewing}</b><span>面试中 / 已查看</span></div>
      <div class="stat"><b>${k.hired}</b><span>已录用</span></div>
    </div>
    <div class="grid g2" style="margin-top:18px;align-items:start">
      <div class="card">
        <div class="between"><b>招聘需求</b><a class="small" href="#/enterprise">全部 →</a></div>
        <div style="margin-top:8px">
          ${d.jobs.map((j) => `
            <a href="#/enterprise" style="display:block;color:inherit;padding:9px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="small">${esc(j.title)}</b>
                <span class="tag ${j.status === "open" ? "green" : "line"}">${j.status === "open" ? "在招" : "已关闭"}</span></div>
              <div class="tiny muted">${esc(j.company)} · ${esc(j.city)} · 收到投递 ${j.applications} 份</div>
            </a>`).join("") || '<div class="empty">还没有岗位，去「企业需求」发布</div>'}
        </div>
      </div>
      <div class="card">
        <div class="between"><b>最近投递</b><a class="small" href="#/apps">全部 →</a></div>
        <div style="margin-top:8px">
          ${d.recent.map((x) => `
            <a href="#/apps" style="display:block;color:inherit;padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="small">${esc(x.candidate)}</b>
                <span class="tag ${x.match >= 70 ? "green" : x.match >= 40 ? "line" : "red"}">契合度 ${x.match}%</span></div>
              <div class="tiny muted">${esc(x.job)} · ${esc(x.status)} · ${esc(x.created_at)}</div>
            </a>`).join("") || '<div class="empty">还没有投递</div>'}
        </div>
      </div>
    </div>`;
}

/* ---------- 能力映射 ---------- */
async function viewMapping() {
  const d = await api("/api/admin/courses");
  const comps = d.competencies;
  const first = d.items[0];
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>课程 · 能力映射</h1>
      <p>每门课对哪些能力项贡献多少分——这是"学完课就有能力"的唯一依据</p></div></div>
    <div class="grid" style="grid-template-columns:300px 1fr;align-items:start">
      <div class="card tight" style="max-height:calc(100vh - 180px);overflow:auto">
        ${d.items.map((c) => `
          <div class="row" style="padding:8px;border-radius:8px;cursor:pointer;${c.id === first.id ? "background:var(--brand-soft)" : ""}"
               data-course="${c.id}">
            <span>${esc(c.title)}</span>
            <span class="grow"></span>
            <span class="tiny muted">${c.contributions.length} 项</span>
          </div>`).join("")}
      </div>
      <div id="map-editor"></div>
    </div>`;
  const open = (cid) => mappingEditor(d.items.find((c) => c.id === cid), comps);
  $$("[data-course]").forEach((el) => el.onclick = () => open(+el.dataset.course));
  open(first.id);
}

function mappingEditor(course, comps) {
  const current = new Map(course.contributions.map((x) => [x.competency_id, x.weight]));
  const rows = comps.map((c) => `
    <div class="row" style="padding:7px 0;border-bottom:1px dashed var(--line)">
      <span class="small"><span class="mono tiny muted">${esc(c.code)}</span> ${esc(c.title)}
        <span class="tiny muted">· ${esc(c.domain)}</span></span>
      <span class="grow"></span>
      <input class="input" type="number" min="0" max="100" step="5" style="width:90px"
             data-comp="${c.id}" value="${current.get(c.id) || 0}">
    </div>`).join("");
  $("#map-editor").innerHTML = `
    <div class="card">
      <div class="between"><div><b>${esc(course.title)}</b>
        <div class="small muted">${esc(course.domain)} · ${esc(course.kind)} · ${course.hours} 课时 · 状态 ${esc(course.status)}</div></div>
        <div style="text-align:right"><div class="tiny muted">当前权重合计</div>
          <b style="font-size:20px" id="sum">${course.contributions.reduce((s, x) => s + x.weight, 0)}</b></div>
      </div>
      <p class="small" style="color:var(--ink-2);margin:8px 0 4px">
        权重表示"完成整门课获得的分数"，同一能力可被多门课叠加（封顶 100）。
        填 0 表示该课不贡献这一能力。</p>
      <div style="max-height:420px;overflow:auto;margin-top:8px">${rows}</div>
      <div class="row" style="justify-content:flex-end;margin-top:14px">
        <button class="btn solid" id="save">保存映射</button>
      </div>
    </div>`;
  const updateSum = () => {
    const total = $$("[data-comp]").reduce((s, i) => s + (+i.value || 0), 0);
    $("#sum").textContent = total;
  };
  $$("[data-comp]").forEach((i) => i.addEventListener("input", updateSum));
  $("#save").onclick = async () => {
    const items = $$("[data-comp]")
      .map((i) => ({ competency_id: +i.dataset.comp, weight: +i.value || 0 }))
      .filter((x) => x.weight > 0);
    try {
      await api("/api/admin/courses/" + course.id + "/competencies", { method: "PUT", body: { items } });
      toast("映射已保存");
      render2();
    } catch (e) { toast(e.message, true); }
  };
}

function render2() { if (location.hash === "#/mapping") route(); }

/* ---------- 学习资源 ---------- */
async function viewResourcesAdmin() {
  const d = await api("/api/admin/resources");
  const comps = await api("/api/admin/courses");
  const kindLabel = { syntax: "语法速查", doc: "官方文档", repo: "开源仓库",
                      course: "体系课程", blog: "社区实践" };
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>学习资源</h1>
      <p>资源挂在能力项下；学员在能力详情与课时页会看到对应推荐</p></div>
      <span class="tag brand">${d.items.length} 条</span></div>
    <div class="grid" style="grid-template-columns:1fr 340px;align-items:start">
      <div class="card" style="padding:0;overflow:hidden">
        <table style="width:100%;border-collapse:collapse;font-size:13px">
          <thead><tr>
            <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">能力项</th>
            <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">资源</th>
            <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">来源</th>
            <th style="padding:10px"></th>
          </tr></thead>
          <tbody>
          ${d.items.map((r) => `
            <tr style="border-top:1px solid var(--line)">
              <td style="padding:9px 10px" class="mono small">${esc(r.competency)}</td>
              <td style="padding:9px 10px"><b>${esc(r.title)}</b>
                <div class="tiny muted">${esc(kindLabel[r.kind] || r.kind)}</div></td>
              <td style="padding:9px 10px" class="small">${esc(r.provider)}</td>
              <td style="padding:9px 10px;text-align:right">
                <button class="btn sm ghost" data-del="${r.id}">删除</button></td>
            </tr>`).join("") || '<tr><td colspan="4"><div class="empty">暂无资源</div></td></tr>'}
          </tbody>
        </table>
      </div>
      <div class="card">
        <b>新增资源</b>
        <div class="col" style="gap:8px;margin-top:10px">
          <select class="select" id="r-comp">
            ${comps.competencies.map((c) => `<option value="${esc(c.code)}">${esc(c.code)} ${esc(c.title)}</option>`).join("")}
          </select>
          <input class="input" id="r-title" placeholder="资源标题">
          <input class="input" id="r-url" placeholder="https://...">
          <div class="grid g2" style="gap:8px">
            <select class="select" id="r-kind">
              <option value="syntax">语法速查</option><option value="doc" selected>官方文档</option>
              <option value="repo">开源仓库</option><option value="course">体系课程</option>
              <option value="blog">社区实践</option>
            </select>
            <input class="input" id="r-provider" placeholder="来源（MDN/W3School/...）">
          </div>
          <input class="input" id="r-note" placeholder="一句话说明">
          <button class="btn solid" id="r-add">添加</button>
        </div>
      </div>
    </div>`;
  $$("[data-del]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/admin/resources/" + b.dataset.del, { method: "DELETE" });
      toast("已删除"); route();
    } catch (e) { toast(e.message, true); }
  });
  $("#r-add").onclick = async () => {
    try {
      await api("/api/admin/resources", { method: "POST", body: {
        competency_code: $("#r-comp").value, title: $("#r-title").value.trim(),
        url: $("#r-url").value.trim(), kind: $("#r-kind").value,
        provider: $("#r-provider").value.trim() || "官方",
        note: $("#r-note").value.trim() } });
      toast("已添加"); route();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------- 证书审核 ---------- */
async function viewCertsAdmin() {
  const d = await api("/api/admin/certificates");
  const pending = d.items.filter((x) => x.status === "pending");
  const done = d.items.filter((x) => x.status !== "pending");
  const row = (c, actionable) => `
    <tr style="border-top:1px solid var(--line)">
      <td style="padding:9px 10px"><b>${esc(c.user)}</b></td>
      <td style="padding:9px 10px"><b>${esc(c.title)}</b>
        <div class="tiny muted">${esc(c.competency ? c.competency.code + " · " + c.competency.title : "")}
          ${c.url ? ` ｜ <a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--red)">链接</a>` : ""}</div></td>
      <td style="padding:9px 10px">${c.weight}</td>
      <td style="padding:9px 10px">
        <span class="tag ${c.status === "approved" ? "green" : c.status === "rejected" ? "line" : "red"}">
          ${c.status === "approved" ? "已通过" : c.status === "rejected" ? "未通过" : "待审核"}</span>
        ${c.reviewer_note ? `<div class="tiny muted">${esc(c.reviewer_note)}</div>` : ""}</td>
      <td style="padding:9px 10px;text-align:right">
        ${actionable ? `<button class="btn sm solid" data-ok="${c.id}">通过</button>
          <button class="btn sm" data-no="${c.id}">驳回</button>` : ""}
      </td>
    </tr>`;
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>证书审核</h1>
      <p>学员提交的证书/作品；通过后按分值计入对应能力项</p></div>
      <span class="tag red">待审核 ${pending.length}</span></div>
    <div class="panel" style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px">
      <table style="width:100%;border-collapse:collapse;font-size:13px">
        <thead><tr>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">学员</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">证据</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">分值</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">状态</th>
          <th style="padding:10px"></th>
        </tr></thead>
        <tbody>
          ${pending.map((c) => row(c, true)).join("") || '<tr><td colspan="5"><div class="empty">没有待审核的证书</div></td></tr>'}
        </tbody>
      </table>
    </div>
    ${done.length ? `<div class="page-head" style="margin-top:22px"><h1 style="font-size:16px">已处理</h1></div>
    <div style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px">
      <table style="width:100%;border-collapse:collapse;font-size:13px"><tbody>
        ${done.map((c) => row(c, false)).join("")}
      </tbody></table></div>` : ""}`;
  $$("[data-ok]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/admin/certificates/" + b.dataset.ok, { method: "PATCH",
        body: { action: "approve", note: "教师核对通过" } });
      toast("已通过，证据已计入能力"); route();
    } catch (e) { toast(e.message, true); }
  });
  $$("[data-no]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/admin/certificates/" + b.dataset.no, { method: "PATCH",
        body: { action: "reject", note: "材料不足，请补充后重新提交" } });
      toast("已驳回"); route();
    } catch (e) { toast(e.message, true); }
  });
}

/* ---------- 项目审核 ---------- */
async function viewProjectReviews() {
  const d = await api("/api/projects/admin/submissions?status_filter=");
  const pending = d.items.filter((x) => x.status === "pending");
  const done = d.items.filter((x) => x.status !== "pending");
  const row = (s, actionable) => `
    <tr style="border-top:1px solid var(--line)">
      <td style="padding:9px 10px"><b>${esc(s.user)}</b><div class="tiny muted">${esc(s.project)}</div></td>
      <td style="padding:9px 10px"><b>${esc(s.task)}</b>
        <div class="tiny muted">${esc(s.content)}${s.url ? ` ｜ <a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--red)">链接</a>` : ""}</div></td>
      <td style="padding:9px 10px"><span class="tag ${s.status === "approved" ? "green" : s.status === "rejected" ? "line" : "red"}">
        ${s.status === "approved" ? "已通过" : s.status === "rejected" ? "需修改" : "待审核"}</span></td>
      <td style="padding:9px 10px;text-align:right">
        ${actionable ? `<button class="btn sm solid" data-pok="${s.id}">通过</button>
          <button class="btn sm" data-pno="${s.id}">打回</button>` : ""}</td>
    </tr>`;
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>项目审核</h1>
      <p>逐项审核交付物；全部通过后自动生成项目证据 + 积分</p></div>
      <span class="tag red">待审核 ${pending.length}</span></div>
    <div style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px">
      <table style="width:100%;border-collapse:collapse;font-size:13px">
        <thead><tr>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">学员 / 项目</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">任务 / 交付</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">状态</th>
          <th style="padding:10px"></th>
        </tr></thead>
        <tbody>${pending.map((s) => row(s, true)).join("") || '<tr><td colspan="4"><div class="empty">没有待审核的提交</div></td></tr>'}</tbody>
      </table>
    </div>
    ${done.length ? `<div class="page-head" style="margin-top:22px"><h1 style="font-size:16px">已处理</h1></div>
    <div style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px">
      <table style="width:100%;border-collapse:collapse;font-size:13px"><tbody>
        ${done.map((s) => row(s, false)).join("")}</tbody></table></div>` : ""}`;
  $$("[data-pok]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/projects/admin/submissions/" + b.dataset.pok, { method: "PATCH",
        body: { action: "approve", feedback: "交付物符合要求", score: 10 } });
      toast("已通过该任务"); route();
    } catch (e) { toast(e.message, true); }
  });
  $$("[data-pno]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/projects/admin/submissions/" + b.dataset.pno, { method: "PATCH",
        body: { action: "reject", feedback: "请补充交付说明或链接" } });
      toast("已打回"); route();
    } catch (e) { toast(e.message, true); }
  });
}

/* ---------- 招聘端：人才筛选 ---------- */
async function viewHire() {
  const d = await api("/api/hire/overview");
  const job = d.jobs[0];
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>人才筛选</h1>
      <p>按岗位技术路线看候选人；企业可签发岗位能力认证、发学习任务</p></div>
      <span class="tag red">企业已发证 ${d.stats.enterprise_certs}</span></div>
    <div class="panel" style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:14px;margin-bottom:14px">
      <div class="between" style="gap:12px;flex-wrap:wrap">
        <div><b>岗位技术路线</b>
          <select class="select" id="talent-job" style="margin-left:8px;max-width:340px">
            ${d.jobs.map((j) => `<option value="${j.job_id}" ${job && j.job_id === job.job_id ? "selected" : ""}>${esc(j.title)} · ${esc(j.company)}</option>`).join("")}
          </select></div>
        <div class="tiny muted">${job ? "路线：" + job.requirements.map((r) => r.code + "≥" + r.required).join(" / ") + "｜" + job.courses.length + " 门课 · " + job.hours + " 学时" : ""}</div>
      </div>
    </div>
    <div id="talent-body" style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px">
      <div class="empty">加载中…</div>
    </div>`;
  const load = async (jobId) => {
    const c = await api(`/api/hire/candidates?job_id=${jobId}`);
    $("#talent-body").innerHTML = `
      <table style="width:100%;border-collapse:collapse;font-size:13px">
        <thead><tr>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">候选人</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">匹配度</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">优势能力</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">证书 / 投递</th>
          <th style="padding:10px"></th>
        </tr></thead>
        <tbody>
          ${c.items.map((s) => `
            <tr style="border-top:1px solid var(--line)">
              <td style="padding:9px 10px"><b>${esc(s.name)}</b><div class="tiny muted">${esc(s.school || "")}</div></td>
              <td style="padding:9px 10px"><b>${s.match}%</b><div class="tiny muted">${s.satisfied}/${s.required} 项</div></td>
              <td style="padding:9px 10px">${s.strengths.map((x) => `<span class="tag line">${esc(x.title)}</span>`).join(" ") || '<span class="tiny muted">—</span>'}</td>
              <td style="padding:9px 10px">${s.certificates.map((x) => `<span class="tag green">${esc(x.title)}</span>`).join(" ") || '<span class="tiny muted">无</span>'}
                <div class="tiny muted">${s.applied ? "已投递 · " + esc(s.application_status) : "未投递"}</div></td>
              <td style="padding:9px 10px;text-align:right">
                <button class="btn sm solid" data-cert="${s.user_id}">签发企业认证</button>
                <button class="btn sm" data-task="${s.user_id}">发学习任务</button>
              </td>
            </tr>`).join("")}
        </tbody>
      </table>`;
    $$("[data-cert]").forEach((b) => b.onclick = async () => {
      try {
        await api("/api/hire/certificates", { method: "POST",
          body: { job_id: +jobId, user_id: +b.dataset.cert } });
        toast("已签发企业认证"); route();
      } catch (e) { toast(e.message, true); }
    });
    $$("[data-task]").forEach((b) => b.onclick = async () => {
      try {
        const r = await api("/api/hire/tasks", { method: "POST",
          body: { job_id: +jobId, user_id: +b.dataset.task, due_days: 14 } });
        toast("学习任务已发出，截止 " + r.due_date); 
      } catch (e) { toast(e.message, true); }
    });
  };
  $("#talent-job").onchange = (e) => load(e.target.value);
  if (job) load(job.job_id);
}

/* ---------- 课程管理（投稿审核 + 上下架） ---------- */
async function viewCourseReview() {
  const d = await api("/api/admin/courses");
  const pending = d.items.filter((c) => c.status === "pending");
  const tag = (s) => ({ published: '<span class="tag green">已上架</span>',
    pending: '<span class="tag red">待审核</span>',
    offline: '<span class="tag line">已下架</span>',
    rejected: '<span class="tag line">已驳回</span>' }[s] || s);
  const row = (c) => `
    <tr style="border-top:1px solid var(--line)">
      <td style="padding:9px 10px"><b>${esc(c.title)}</b><div class="tiny muted">${esc(c.domain)} · ${esc(c.kind)} · ${c.lessons} 课时 · ${esc(c.teacher || "")}</div></td>
      <td style="padding:9px 10px">${tag(c.status)}</td>
      <td style="padding:9px 10px;text-align:right">
        ${c.status === "pending" ? `<button class="btn sm solid" data-pub="${c.id}">通过上架</button>
          <button class="btn sm" data-rej="${c.id}">驳回</button>` : ""}
        ${c.status === "published" ? `<button class="btn sm" data-off="${c.id}">下架</button>` : ""}
        ${c.status === "offline" || c.status === "rejected" ? `<button class="btn sm solid" data-pub="${c.id}">重新上架</button>` : ""}
      </td>
    </tr>`;
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>课程管理</h1>
      <p>老师投稿需通过审核才能上架；上架后可被学员看到</p></div>
      <span class="tag red">待审核 ${pending.length}</span></div>
    <div style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px">
      <table style="width:100%;border-collapse:collapse;font-size:13px">
        <thead><tr>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">课程</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">状态</th>
          <th style="padding:10px"></th>
        </tr></thead>
        <tbody>${d.items.map(row).join("")}</tbody>
      </table>
    </div>`;
  const setStatus = async (id, status) => {
    try {
      await api(`/api/admin/courses/${id}/status`, { method: "PATCH", body: { status } });
      toast("已更新"); route();
    } catch (e) { toast(e.message, true); }
  };
  $$("[data-pub]").forEach((b) => b.onclick = () => setStatus(b.dataset.pub, "published"));
  $$("[data-off]").forEach((b) => b.onclick = () => setStatus(b.dataset.off, "offline"));
  $$("[data-rej]").forEach((b) => b.onclick = () => setStatus(b.dataset.rej, "rejected"));
}

/* ---------- 企业需求（岗位→学习需求） ---------- */
async function viewEnterprise() {
  const d = await api("/api/admin/jobs");
  const cr = await api("/api/courses");
  d.courses = cr.items || [];
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>企业岗位学习需求</h1>
      <p>企业岗位要求 → 自动折算需要学习哪些课、多少学时</p></div></div>
    <div class="grid" style="grid-template-columns:1fr 360px;align-items:start">
      <div style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:4px 8px">
        <table style="width:100%;border-collapse:collapse;font-size:13px">
          <thead><tr>
            <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">岗位</th>
            <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">能力要求</th>
            <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">学习需求</th>
          </tr></thead>
          <tbody>
            ${d.items.map((j) => `
              <tr style="border-top:1px solid var(--line)">
                <td style="padding:9px 10px"><b>${esc(j.title)}</b><div class="tiny muted">${esc(j.company)} · ${esc(j.city)}</div></td>
                <td style="padding:9px 10px">${j.requirements.map((r) => `<span class="tag line">${esc(r.code)} ${r.required}</span>`).join(" ")}</td>
                <td style="padding:9px 10px"><b>${j.learning.hours}</b> 学时
                  <div class="tiny muted">${j.learning.courses.map((c) => esc(c.title)).join("、") || "暂无课程覆盖"}</div></td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>
      <div style="background:#fff;border:1px solid var(--line);border-radius:6px;padding:14px">
        <b>发布企业岗位需求</b>
        <div class="col" style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <input class="input" id="jb-title" placeholder="岗位名称">
          <input class="input" id="jb-company" placeholder="企业名称">
          <div class="row" style="gap:8px">
            <input class="input" id="jb-city" value="深圳" style="flex:1">
            <input class="input" id="jb-min" type="number" placeholder="薪资下限" style="flex:1">
            <input class="input" id="jb-max" type="number" placeholder="上限" style="flex:1">
          </div>
          <div class="between"><span class="small muted">能力要求（可添加多条，分别设置要求分）</span>
            <button class="btn sm" id="jb-addreq">＋ 添加需求</button></div>
          <div id="jb-reqs"></div>
          <div class="between"><span class="small muted">企业指定课程（可选，供候选人学习）</span>
            <button class="btn sm" id="jb-ai">AI 推荐课程</button></div>
          <div id="jb-course-box" style="max-height:150px;overflow:auto;border:1px solid var(--line);border-radius:4px;padding:8px">
            ${(d.courses || []).map((c) => `<label class="chk" style="margin:2px 4px 2px 0"><input type="checkbox" class="jb-course" value="${c.id}"> ${esc(c.title)}</label>`).join("") || '<span class="tiny muted">暂无可选课程</span>'}
          </div>
          <div id="jb-ai-result" class="tiny muted"></div>
          <textarea class="textarea" id="jb-desc" placeholder="岗位职责/要求描述"></textarea>
          <button class="btn solid" id="jb-save">发布需求</button>
        </div>
      </div>
    </div>`;
  const addReq = (code = "", score = 60) => {
    const box = $("#jb-reqs");
    const row = document.createElement("div");
    row.className = "row jb-req";
    row.style.cssText = "gap:6px;margin-top:6px;align-items:center";
    row.innerHTML = `<select class="select jb-req-code" style="flex:1">
        ${d.competencies.map((c) => `<option value="${esc(c.code)}" ${c.code === code ? "selected" : ""}>${esc(c.code)} ${esc(c.title)}</option>`).join("")}
      </select>
      <input class="input jb-req-score" type="number" min="0" max="100" value="${score}" style="width:78px" title="要求分">
      <button class="btn sm ghost" data-delreq title="移除">×</button>`;
    row.querySelector("[data-delreq]").onclick = () => row.remove();
    box.appendChild(row);
  };
  $("#jb-addreq").onclick = () => addReq();
  addReq();

  $("#jb-save").onclick = async () => {
    const reqs = $$(".jb-req").map((row) => ({
      code: row.querySelector(".jb-req-code").value,
      required: +row.querySelector(".jb-req-score").value || 60,
    })).filter((x) => x.code);
    const courseIds = $$("#jb-course-box .jb-course").filter((x) => x.checked)
      .map((x) => +x.value);
    if (!reqs.length) { toast("至少勾选一个能力要求", true); return; }
    try {
      await api("/api/admin/jobs", { method: "POST", body: {
        title: $("#jb-title").value.trim(), company: $("#jb-company").value.trim(),
        city: $("#jb-city").value.trim(), salary_min: +$("#jb-min").value || 0,
        salary_max: +$("#jb-max").value || 0, description: $("#jb-desc").value.trim(),
        requirements: reqs, course_ids: courseIds } });
      toast("岗位需求已发布"); route();
    } catch (e) { toast(e.message, true); }
  };

  $("#jb-ai").onclick = async () => {
    const codes = [...new Set($$(".jb-req-code").map((s) => s.value).filter(Boolean))];
    if (!codes.length) { toast("先勾选能力要求", true); return; }
    try {
      const r = await api("/api/admin/jobs/ai-courses", {
        method: "POST", body: { competencies: codes } });
      $("#jb-ai-result").innerHTML = r.items.map((x) => `
        <div class="between" style="padding:4px 0;border-bottom:1px solid #eee">
          <span class="small">${x.emoji} ${esc(x.title)} · ${x.hours} 学时</span>
          <button class="btn sm" data-pick="${x.id}">加入</button>
        </div>`).join("") || "没有匹配课程";
      $$("[data-pick]").forEach((b) => b.onclick = () => {
        const inp = $$(`.jb-course[value="${b.dataset.pick}"]`)[0];
        if (inp) { inp.checked = true; toast("已加入指定课程"); }
        else toast("该课程未上架，无法指定", true);
      });
    } catch (e) { toast(e.message, true); }
  };
}







/* ---------- 招聘端：工程检测（电路图 + 程序） ---------- */
async function viewHardwareAdmin() {
  const d = await api("/api/hardware/all");
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>工程检测</h1>
      <p>候选人上传电路图、EDA、网表与 C 程序，AI 检测后给出评分和建议，供企业评审</p></div></div>
    <div class="card">
      <table style="width:100%;border-collapse:collapse;font-size:13.5px">
        <thead><tr>
          <th style="text-align:left;padding:9px 10px;color:var(--muted);font-size:12px">候选人</th>
          <th style="text-align:left;padding:9px 10px;color:var(--muted);font-size:12px">提交</th>
          <th style="text-align:center;padding:9px 10px;color:var(--muted);font-size:12px">AI 评分</th>
          <th style="text-align:left;padding:9px 10px;color:var(--muted);font-size:12px">结论</th>
          <th style="text-align:left;padding:9px 10px;color:var(--muted);font-size:12px">材料</th>
          <th style="text-align:left;padding:9px 10px;color:var(--muted);font-size:12px">时间</th>
          <th style="text-align:right;padding:9px 10px;color:var(--muted);font-size:12px">操作</th>
        </tr></thead>
        <tbody>
        ${d.items.map((x) => {
          const fb = x.feedback || {};
          const tags = ["circuit_image", "eda_file", "netlist_file", "program_file"]
            .map((k) => `<span class="tag ${x[k] ? "green" : "line"}" style="margin-right:3px">${x[k] ? "✓" : "—"}${({circuit_image:"图",eda_file:"EDA",netlist_file:"网表",program_file:"程序"})[k]}</span>`).join("");
          return `<tr style="border-top:1px solid var(--line)">
            <td style="padding:9px 10px"><b>${esc(x.candidate)}</b><div class="tiny muted">${esc(x.school || "")}</div></td>
            <td style="padding:9px 10px" class="small">${esc(x.title)}</td>
            <td style="padding:9px 10px;text-align:center"><b style="font-size:16px">${x.score == null ? "—" : x.score}</b></td>
            <td style="padding:9px 10px"><span class="tag ${x.score == null ? "line" : x.score >= 70 ? "green" : x.score >= 45 ? "line" : "red"}">${x.score == null ? "未检测" : esc(fb.decision || "")}</span></td>
            <td style="padding:9px 10px">${tags}</td>
            <td style="padding:9px 10px" class="small muted">${esc(x.created_at)}</td>
            <td style="padding:9px 10px;text-align:right"><button class="btn sm" data-hw="${x.id}">详情</button></td>
          </tr>`;
        }).join("") || '<tr><td colspan="7"><div class="empty">还没有工程提交</div></td></tr>'}
        </tbody>
      </table>
    </div>`;

  $$("[data-hw]").forEach((b) => b.onclick = () => {
    const x = d.items.find((i) => i.id === +b.dataset.hw);
    const fb = x.feedback || {};
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    const files = [["电路预览图", x.circuit_image], ["EDA 源文件", x.eda_file],
                   ["网表文件", x.netlist_file], ["程序压缩包", x.program_file],
                   ["操作录屏", x.recording]];
    mask.innerHTML = `
      <div class="modal wide">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">${esc(x.candidate)} · ${esc(x.title)}</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <div class="row" style="gap:8px;margin-bottom:10px">
          <span class="tag ${x.score == null ? "line" : x.score >= 70 ? "green" : x.score >= 45 ? "line" : "red"}">AI ${x.score == null ? "未检测" : x.score + " 分 · " + (fb.decision || "")}</span>
          ${Object.entries(fb.dimensions || {}).map(([k, v]) => `<span class="tag line">${esc(k)} ${v}</span>`).join("")}
        </div>
        <div class="small" style="white-space:pre-wrap;line-height:1.7">${esc(x.description || "没有填写电路说明")}</div>
        <div class="card tight" style="margin-top:10px;background:#fafafa">
          <b class="small">上传材料${x.category ? " · " + esc(x.category) : ""}</b>
          <div style="margin-top:6px">${files.map(([n, u]) => u
            ? `<a class="tag green" style="text-decoration:none;margin:2px 4px 2px 0" href="${esc(u)}" target="_blank" rel="noopener">${n}（查看）</a>`
            : `<span class="tag line" style="margin:2px 4px 2px 0">${n} 缺失</span>`).join("")}</div>
        </div>
        <div class="card tight" style="margin-top:10px">
          <b class="small">AI 反馈</b>
          <ul class="small" style="margin:6px 0 0 16px">${(fb.feedback || []).map((t) => `<li>${esc(t)}</li>`).join("") || '<li>暂无</li>'}</ul>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((c) => c.onclick = close);
  });
}



/* ---------- 招聘端：AI 面试（一键发布 + 复制链接） ---------- */
async function viewHireInterviews() {
  const jobs = (await api("/api/admin/jobs")).items || [];
  const apps = (await api("/api/admin/applications")).items || [];
  const cands = [];
  const seen = new Set();
  apps.forEach((a) => {
    if (a.user_id && !seen.has(a.user_id)) {
      seen.add(a.user_id);
      cands.push({ id: a.user_id, name: a.candidate, job: a.job });
    }
  });
  const dirs = [
    { key: "programming", label: "编程能力" },
    { key: "computer_org", label: "计算机组成原理" },
    { key: "network", label: "网络工程技术" },
    { key: "hardware", label: "硬件理解与画图" },
  ];
  let invites = [];
  try { invites = (await api("/api/admin/interview-invites")).items || []; } catch (e) { invites = []; }

  $("#main").innerHTML = `
    <div class="page-head"><div><h1>AI 面试 · 初筛</h1>
      <p>一键发布企业 AI 面试并复制链接；下方直接查看候选人初筛分数、工程检测与面试问答</p></div></div>
    <div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start">
      <div class="card" style="padding:16px">
        <b>一键发布 AI 面试</b>
        <div style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <select class="select" id="hiv-job"><option value="">不绑定岗位</option>
            ${jobs.map((j) => `<option value="${j.id}">${esc(j.title)} · ${esc(j.company)}</option>`).join("")}</select>
          <select class="select" id="hiv-dir">
            ${dirs.map((x) => `<option value="${x.key}">${esc(x.label)}</option>`).join("")}</select>
          <input class="input" id="hiv-title" placeholder="面试名称，如 网络工程师初筛" value="网络工程师初筛">
          <select class="select" id="hiv-cand"><option value="">只生成链接（不发聊天）</option>
            ${cands.map((c) => `<option value="${c.id}">同时发送给：${esc(c.name)} · ${esc(c.job)}</option>`).join("")}</select>
          <div class="row" style="gap:8px;align-items:center">
            <input class="input" id="hiv-days" type="number" value="7" min="1" max="30" style="width:90px">
            <span class="small muted">天有效</span>
            <button class="btn solid" id="hiv-publish" style="flex:1">一键发布</button>
          </div>
        </div>
        <div id="hiv-result" style="margin-top:10px"></div>
      </div>
      <div class="card" style="padding:16px">
        <div class="between"><b>面试链接</b><span class="tiny muted">${invites.length} 条</span></div>
        <div style="margin-top:8px;max-height:420px;overflow:auto">
          ${invites.map((x) => `
            <div style="padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="small">${esc(x.title || "企业 AI 面试")}</b>
                <span class="tag ${x.status === "open" ? "green" : "line"}">${x.status === "open" ? "待使用" : x.status === "used" ? "已使用" : "已过期"}</span></div>
              <div class="tiny muted">${esc(x.job || "不绑定岗位")} · ${esc(x.direction_label)} · 有效至 ${esc(x.expires_at)}</div>
              ${x.candidate ? `<div class="tiny muted">候选人 ${esc(x.candidate)} · 开始 ${esc(x.used_at)}</div>` : ""}
              <div class="row" style="gap:6px;margin-top:4px">
                <input class="input" value="${location.origin}/#/interview?invite=${esc(x.token)}&direction=${esc(x.direction || "")}" readonly style="flex:1;font-size:11px">
                <button class="btn sm" data-copy-link="${esc(x.token)}" data-dir="${esc(x.direction || "")}">复制链接</button>
              </div>
            </div>`).join("") || '<div class="empty">还没有发布过面试</div>'}
        </div>
      </div>
    </div>
    <div id="hiv-screen" style="margin-top:16px"></div>`;

  // 右边框高度跟随左框，避免左侧被拉长
  (() => {
    const cards = [...document.querySelectorAll("#main .grid > .card")].slice(0, 2);
    if (cards.length < 2) return;
    requestAnimationFrame(() => {
      const lh = cards[0].offsetHeight;
      const right = cards[1];
      right.style.height = lh + "px";
      right.style.overflow = "hidden";
      const list = right.querySelector('div[style*="max-height"]');
      if (list) list.style.maxHeight = Math.max(120, lh - 70) + "px";
    });
  })();

  $("#hiv-publish").onclick = async () => {
    const btn = $("#hiv-publish");
    btn.disabled = true; btn.textContent = "发布中…";
    try {
      const r = await api("/api/admin/interview-invites", { method: "POST", body: {
        job_id: $("#hiv-job").value ? +$("#hiv-job").value : null,
        direction: $("#hiv-dir").value,
        candidate_id: $("#hiv-cand").value ? +$("#hiv-cand").value : null,
        title: $("#hiv-title").value.trim() || "企业 AI 面试",
        days: +$("#hiv-days").value || 7 } });
      const link = location.origin + r.link;
      $("#hiv-result").innerHTML = `<div class="card tight" style="background:#fff8f8">
        <b class="small">已发布${r.sent_to ? "，并发送到与 " + esc(r.sent_to) + " 的聊天" : ""}</b>
        <div class="row" style="gap:6px;margin-top:6px">
          <input class="input" id="hiv-link" value="${esc(link)}" readonly style="flex:1">
          <button class="btn sm solid" id="hiv-copy">复制链接</button>
        </div>
      </div>`;
      const copy = async (text) => {
        try { await navigator.clipboard.writeText(text); toast("链接已复制"); }
        catch (e) { const inp = $("#hiv-link"); inp.select(); document.execCommand("copy"); toast("链接已复制"); }
      };
      $("#hiv-copy").onclick = () => copy(link);
      copy(link);
    } catch (e) { toast(e.message, true); }
    btn.disabled = false; btn.textContent = "一键发布";
  };
  $$("[data-copy-link]").forEach((b) => b.onclick = () => {
    const link = location.origin + "/#/interview?invite=" + b.dataset.copyLink
      + (b.dataset.dir ? "&direction=" + b.dataset.dir : "");
    const row = b.closest("div");
    const inp = row ? row.querySelector("input") : null;
    if (inp) {
      inp.focus(); inp.select();
      try { document.execCommand("copy"); } catch (e) {}
      toast("链接已复制");
      return;
    }
    navigator.clipboard.writeText(link).then(() => toast("链接已复制"))
      .catch(() => toast("请手动复制：" + link, true));
  });
  renderHireScreening();
}

/* 合并页：AI 初筛表格 */
async function renderHireScreening() {
  const box = $("#hiv-screen");
  if (!box) return;
  const d = await api("/api/admin/ai-screening");
  let hw = { items: [] };
  try { hw = await api("/api/hardware/all"); } catch (e) {}
  const hwBy = {};
  (hw.items || []).forEach((x) => {
    if (!hwBy[x.candidate]) hwBy[x.candidate] = [];
    hwBy[x.candidate].push(x);
  });
  box.innerHTML = `
    <div class="between" style="margin-bottom:10px"><b style="font-size:16px">AI 初筛 · 候选人</b>
      <span class="tiny muted">${d.items.length} 位投递候选人</span></div>
    <div id="hiv-screen-table"></div>`;
  const bar = (v) => `<div style="height:5px;background:#f0f0f0;border-radius:3px;margin-top:3px;overflow:hidden"><div style="height:100%;width:${v}%;background:${v >= 70 ? "#1f9d55" : v >= 45 ? "#d69e2e" : "#c7000b"}"></div></div>`;
  $("#hiv-screen-table").innerHTML = `
    <div class="card" style="padding:10px">
      <table style="width:100%;border-collapse:collapse;font-size:13px">
        <thead><tr>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">候选人</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">岗位</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">编程</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">计组</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">网络</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">硬件</th>
          <th style="text-align:center;padding:8px 10px;color:var(--muted);font-size:12px">工程</th>
          <th style="text-align:center;padding:8px 10px;color:var(--muted);font-size:12px">综合</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">建议</th>
          <th style="text-align:right;padding:8px 10px;color:var(--muted);font-size:12px">操作</th>
        </tr></thead>
        <tbody>
        ${(d.items || []).map((x) => {
          const list = hwBy[x.candidate] || [];
          const last = list.length ? list[0] : null;
          return `<tr style="border-top:1px solid var(--line)">
            <td style="padding:9px 10px"><b>${esc(x.candidate)}</b><div class="tiny muted">${esc(x.school || "")}</div></td>
            <td style="padding:9px 10px" class="small">${esc(x.job)}<div class="tiny muted">匹配 ${x.match}%</div></td>
            ${x.tracks.map((t) => `<td style="padding:9px 10px;width:64px"><b class="small">${t.score}</b>${bar(t.score)}</td>`).join("")}
            <td style="padding:9px 10px;text-align:center">${last ? `<b>${last.score == null ? "—" : last.score}</b>` : '<span class="tiny muted">未提交</span>'}</td>
            <td style="padding:9px 10px;text-align:center"><b style="font-size:15px">${x.overall}</b></td>
            <td style="padding:9px 10px"><span class="tag ${x.decision === "建议通过" ? "green" : x.decision === "待定" ? "line" : "red"}">${esc(x.decision)}</span></td>
            <td style="padding:9px 10px;text-align:right">
              <button class="btn sm" data-hsview="${x.id}">详情</button>
              <button class="btn sm solid" data-hsinvite="${x.id}">邀请面试</button>
            </td>
          </tr>`;
        }).join("") || '<tr><td colspan="10"><div class="empty">暂无投递</div></td></tr>'}
        </tbody>
      </table>
    </div>`;

  $$("[data-hsinvite]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/admin/applications/" + b.dataset.hsinvite, { method: "PATCH", body: { status: "面试中" } });
      toast("已邀请面试"); renderHireScreening();
    } catch (e) { toast(e.message, true); }
  });
  $$("[data-hsview]").forEach((b) => b.onclick = () => {
    const x = d.items.find((i) => i.id === +b.dataset.hsview);
    if (!x) return;
    const list = hwBy[x.candidate] || [];
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal wide">
        <div class="between" style="margin-bottom:10px"><b style="font-size:17px">${esc(x.candidate)} · ${esc(x.job)}</b>
          <button class="btn sm ghost" data-close>关闭</button></div>
        <div class="row" style="gap:8px;margin-bottom:10px">
          <span class="tag ${x.overall >= 70 ? "green" : x.overall >= 45 ? "line" : "red"}">综合 ${x.overall}</span>
          <span class="tag line">岗位匹配 ${x.match}%</span>
          <span class="tag ${x.decision === "建议通过" ? "green" : x.decision === "待定" ? "line" : "red"}">${esc(x.decision)}</span>
        </div>
        ${x.tracks.map((t) => `<div style="margin-bottom:8px"><div class="between"><span class="small">${esc(t.label)}</span><b>${t.score}</b></div>${bar(t.score)}</div>`).join("")}
        ${list.length ? `<div class="card tight" style="margin-top:8px;background:#fafafa"><b class="small">工程检测</b>
          ${list.map((h) => `<div class="tiny" style="margin-top:4px">${esc(h.title)} · ${h.score == null ? "未检测" : h.score + " 分"} ${h.recording ? "· 有录屏" : ""}</div>`).join("")}</div>` : ""}
        ${x.interview ? (() => {
          const techCats = ["编程", "计组", "网络", "硬件", "技术", "编码"];
          const turns = x.interview.turns || [];
          const hr = turns.filter((t) => !techCats.includes(t.cat));
          const tech = turns.filter((t) => techCats.includes(t.cat));
          const render = (arr) => arr.map((t) => `<div style="padding:5px 0;border-bottom:1px solid #f2f2f2"><div class="tiny muted">${esc(t.cat)} · ${t.score} 分</div><div class="small"><b>问：</b>${esc(t.q)}</div><div class="small muted"><b>答：</b>${esc(t.a || "（未作答）")}</div></div>`).join("") || '<div class="tiny muted">暂无</div>';
          return `<div class="card tight" style="margin-top:8px"><b class="small">HR 视角</b>${render(hr)}</div>
                  <div class="card tight" style="margin-top:8px"><b class="small">技术岗视角</b>${render(tech)}</div>`;
        })() : ""}
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((c) => c.onclick = close);
  });
}

/* ---------- 招聘端：AI 初筛 ---------- */
async function viewScreening() {
  const d = await api("/api/admin/ai-screening");
  const hw = await api("/api/hardware/all");
  const hwBy = {};
  (hw.items || []).forEach((x) => {
    if (!hwBy[x.candidate]) hwBy[x.candidate] = [];
    hwBy[x.candidate].push(x);
  });
  const bar = (v) => `<div style="height:5px;background:#f0f0f0;border-radius:3px;margin-top:3px;overflow:hidden"><div style="height:100%;width:${v}%;background:${v >= 70 ? "#1f9d55" : v >= 45 ? "#d69e2e" : "#c7000b"}"></div></div>`;
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>AI 初筛</h1>
      <p>按编程、计组、网络、硬件四个方向给候选人打分，辅助企业决定是否进入面试</p></div>
      <a class="btn solid" href="#/hireiv">AI 面试发布</a></div>
    <div class="card">
      <table style="width:100%;border-collapse:collapse;font-size:13px">
        <thead><tr>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">候选人</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">岗位</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">编程</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">计组</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">网络</th>
          <th style="padding:8px 10px;color:var(--muted);font-size:12px">硬件</th>
          <th style="text-align:center;padding:8px 10px;color:var(--muted);font-size:12px">工程检测</th>
          <th style="text-align:center;padding:8px 10px;color:var(--muted);font-size:12px">综合</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">建议</th>
          <th style="text-align:right;padding:8px 10px;color:var(--muted);font-size:12px">操作</th>
        </tr></thead>
        <tbody>
        ${d.items.map((x) => `
          <tr style="border-top:1px solid var(--line)">
            <td style="padding:9px 10px"><b>${esc(x.candidate)}</b><div class="tiny muted">${esc(x.school || "")}</div></td>
            <td style="padding:9px 10px" class="small">${esc(x.job)}<div class="tiny muted">岗位匹配 ${x.match}%</div></td>
            ${x.tracks.map((t) => `<td style="padding:9px 10px;width:80px"><b class="small">${t.score}</b>${bar(t.score)}</td>`).join("")}
            <td style="padding:9px 10px;text-align:center">${(() => {
              const list = hwBy[x.candidate] || [];
              const last = list.length ? list[0] : null;
              return last ? `<b>${last.score == null ? "—" : last.score}</b><div class="tiny muted">${last.score == null ? "待检测" : (last.feedback && last.feedback.decision) || ""}</div>` : '<span class="tiny muted">未提交</span>';
            })()}</td>
            <td style="padding:9px 10px;text-align:center"><b style="font-size:16px">${x.overall}</b></td>
            <td style="padding:9px 10px"><span class="tag ${x.decision === "建议通过" ? "green" : x.decision === "待定" ? "line" : "red"}">${esc(x.decision)}</span><div class="tiny muted">${x.interview_count ? "AI 面试 " + x.interview_score + " 分" : "未面试"}</div></td>
            <td style="padding:9px 10px;text-align:right">
              <button class="btn sm" data-view="${x.id}">详情</button>
              <button class="btn sm solid" data-invite="${x.id}">邀请面试</button>
            </td>
          </tr>`).join("") || '<tr><td colspan="9"><div class="empty">暂无投递</div></td></tr>'}
        </tbody>
      </table>
    </div>`;

  $$("[data-view]").forEach((b) => b.onclick = () => {
    const x = d.items.find((i) => i.id === +b.dataset.view);
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal wide">
        <div class="between" style="margin-bottom:10px"><b style="font-size:17px">${esc(x.candidate)} · AI 初筛详情</b>
          <button class="btn sm ghost" data-close>关闭</button></div>
        <div class="small muted" style="margin-bottom:10px">${esc(x.job)} · ${esc(x.decision)} · ${esc(x.note)}</div>
        ${x.tracks.map((t) => `<div style="margin-bottom:8px"><div class="between"><span class="small">${esc(t.label)}</span><b>${t.score}</b></div>${bar(t.score)}</div>`).join("")}
        ${x.interview ? (() => {
          const techCats = ["编程", "计组", "网络", "硬件", "技术", "编码"];
          const turns = x.interview.turns || [];
          const hrTurns = turns.filter((t) => !techCats.includes(t.cat));
          const techTurns = turns.filter((t) => techCats.includes(t.cat));
          const render = (list) => list.map((t) => `
            <div style="padding:8px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="tiny muted">${esc(t.cat)}${t.followup ? "（追问）" : ""}</b>
                <span class="tag ${t.score >= 70 ? "green" : t.score >= 50 ? "line" : "red"}">${t.score} 分</span></div>
              <div class="small" style="margin-top:3px"><b>问：</b>${esc(t.q)}</div>
              <div class="small muted" style="margin-top:2px;white-space:pre-wrap"><b>答（转写）：</b>${esc(t.a || "（未作答）")}</div>
              ${t.feedback ? `<div class="tiny muted" style="margin-top:2px">反馈：${esc(t.feedback)}</div>` : ""}
            </div>`).join("") || '<div class="tiny muted">暂无记录</div>';
          return `
        <div class="card tight" style="margin-top:10px">
          <div class="between"><b class="small">HR 视角 · 经历与软技能</b>
            <span class="tiny muted">${esc(x.interview.title)} · ${esc(x.interview.date)} · ${x.interview.score} 分</span></div>
          ${render(hrTurns)}
        </div>
        <div class="card tight" style="margin-top:10px">
          <div class="between"><b class="small">技术岗视角 · 技术题</b>
            <span class="tiny muted">仅技术面试官查看</span></div>
          ${render(techTurns)}
        </div>`;
        })() : ""}
        ${(hwBy[x.candidate] || []).length ? `
        <div class="card tight" style="margin-top:10px">
          <b class="small">工程材料检测（${(hwBy[x.candidate] || []).length} 份）</b>
          ${(hwBy[x.candidate] || []).map((h) => `
            <div style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><span class="small">${esc(h.title)}</span>
                <span class="tag ${h.score == null ? "line" : h.score >= 70 ? "green" : h.score >= 45 ? "line" : "red"}">${h.score == null ? "未检测" : h.score + " 分"}</span></div>
              <div class="tiny muted">${(h.feedback && h.feedback.feedback || []).slice(0, 3).map((t) => esc(t)).join("；") || "暂无 AI 反馈"}</div>
              <div style="margin-top:3px">${["circuit_image","eda_file","netlist_file","program_file"].map((k) => h[k] ? `<a class="tag green" style="text-decoration:none;margin-right:3px" href="${esc(h[k])}" target="_blank" rel="noopener">${({circuit_image:"电路图",eda_file:"EDA",netlist_file:"网表",program_file:"程序"})[k]}</a>` : "").join("")}</div>
            </div>`).join("")}
        </div>` : ""}
        <div class="card tight" style="margin-top:10px;background:#fafafa">
          <b class="small">各方向练习/实验室资源</b>
          ${x.resources.map((g) => `<div small style="margin-top:6px"><b class="small">${esc(g.label)}</b>
            ${g.items.map((r) => r.url ? `<a class="tag green" style="text-decoration:none;margin-left:4px" href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.name)}</a>` : `<span class="tag line" style="margin-left:4px">${esc(r.name)}</span>`).join("")}
          </div>`).join("")}
        </div>
        <div class="row" style="justify-content:flex-end;margin-top:12px">
          <button class="btn solid" data-invite="${x.id}">邀请面试</button>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((c) => c.onclick = close);
    mask.querySelectorAll("[data-invite]").forEach((c) => c.onclick = async () => {
      try {
        await api("/api/admin/applications/" + x.id, { method: "PATCH", body: { status: "面试中" } });
        toast("已邀请面试"); close(); route();
      } catch (e) { toast(e.message, true); }
    });
  });

  $$("[data-invite]").forEach((b) => b.onclick = async () => {
    try {
      await api("/api/admin/applications/" + b.dataset.invite, { method: "PATCH", body: { status: "面试中" } });
      toast("已邀请面试，状态更新为面试中"); route();
    } catch (e) { toast(e.message, true); }
  });
  const ib = $("#sc-invite");
  if (ib) ib.onclick = () => openInterviewInvite(d);
}

async function openInterviewInvite(d) {
  const jobs = (await api("/api/admin/jobs")).items || [];
  const apps = (await api("/api/admin/applications")).items || [];
  const cands = [];
  const seen = new Set();
  apps.forEach((a) => {
    if (a.user_id && !seen.has(a.user_id)) {
      seen.add(a.user_id);
      cands.push({ id: a.user_id, name: a.candidate, job: a.job });
    }
  });
  const dirs = d.directions || [];
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:10px"><b style="font-size:17px">生成企业 AI 面试链接</b>
        <button class="btn sm ghost" data-close>关闭</button></div>
      <div class="grid" style="grid-template-columns:1fr 1fr;gap:8px">
        <select class="select" id="ivj-job"><option value="">不绑定岗位</option>
          ${jobs.map((j) => `<option value="${j.id}">${esc(j.title)} · ${esc(j.company)}</option>`).join("")}</select>
        <select class="select" id="ivj-dir">
          ${dirs.map((x) => `<option value="${x.key}">${esc(x.label)}</option>`).join("")}</select>
        <select class="select" id="ivj-cand">
          <option value="">只生成链接（不发送聊天）</option>
          ${cands.map((c) => `<option value="${c.id}">发送给：${esc(c.name)} · ${esc(c.job)}</option>`).join("")}
        </select>
        <input class="input" id="ivj-title" placeholder="面试名称，如 网络工程师初筛">
        <input class="input" id="ivj-days" type="number" value="7" min="1" max="30" title="有效期（天）">
        <button class="btn solid" id="ivj-create" style="align-self:end">生成链接</button>
      </div>
      <div id="ivj-result" style="margin-top:10px"></div>
      <div class="card tight" style="margin-top:12px;background:#fafafa">
        <b class="small">已生成的链接</b>
        <div id="ivj-list" class="small" style="margin-top:6px">加载中…</div>
      </div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
  const load = async () => {
    const r = await api("/api/admin/interview-invites");
    $("#ivj-list").innerHTML = (r.items || []).map((x) => `
      <div style="padding:5px 0;border-bottom:1px solid #eee">
        <div class="between"><b class="small">${esc(x.title || "企业 AI 面试")}</b>
          <span class="tag ${x.status === "open" ? "green" : "line"}">${x.status === "open" ? "待使用" : x.status === "used" ? "已使用" : "已过期"}</span></div>
        <div class="tiny muted">${esc(x.job || "不绑定岗位")} · ${esc(x.direction_label)} · 生成 ${esc(x.created_at)} · 有效期至 ${esc(x.expires_at)}</div>
        ${x.candidate ? `<div class="tiny muted">候选人：${esc(x.candidate)} · 开始时间 ${esc(x.used_at)}</div>` : ""}
        <div class="tiny"><a href="/#/interview?invite=${esc(x.token)}&direction=${esc(x.direction || "")}" target="_blank">/#/interview?invite=${esc(x.token)}&direction=${esc(x.direction || "")}</a></div>
      </div>`).join("") || '<div class="tiny muted">还没有生成链接</div>';
  };
  $("#ivj-create").onclick = async () => {
    try {
      const r = await api("/api/admin/interview-invites", { method: "POST", body: {
        job_id: $("#ivj-job").value ? +$("#ivj-job").value : null,
        direction: $("#ivj-dir").value,
        candidate_id: $("#ivj-cand").value ? +$("#ivj-cand").value : null,
        title: $("#ivj-title").value.trim() || "企业 AI 面试",
        days: +$("#ivj-days").value || 7 } });
      const link = location.origin + r.link;
      $("#ivj-result").innerHTML = `<div class="card tight" style="background:#fff8f8">
        <b class="small">链接已生成</b>
        <div class="row" style="gap:8px;margin-top:6px">
          <input class="input" id="ivj-link" value="${esc(link)}" readonly style="flex:1">
          <button class="btn sm solid" id="ivj-copy">复制</button>
        </div>
        <div class="tiny muted" style="margin-top:4px">${r.sent_to ? "已发送到与 " + esc(r.sent_to) + " 的聊天；" : ""}候选人登录后打开链接即可开始。</div>
      </div>`;
      $("#ivj-copy").onclick = async () => {
        try { await navigator.clipboard.writeText(link); toast("已复制链接"); }
        catch (e) { $("#ivj-link").select(); document.execCommand("copy"); toast("已复制"); }
      };
      load();
    } catch (e) { toast(e.message, true); }
  };
  load();
}

/* ---------- 招聘端：提升课程 ---------- */
async function viewHireCourses() {
  const d = await api("/api/admin/jobs");
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>提升课程</h1>
      <p>按岗位能力要求推荐平台课程，候选人学习后即可补齐岗位所需能力</p></div>
      <a class="btn solid" href="#/upload/new">＋ 企业发布课程</a></div>
    <div class="card">
      <table style="width:100%;border-collapse:collapse;font-size:13.5px">
        <thead><tr>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">岗位</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">能力要求</th>
          <th style="text-align:left;padding:10px;color:var(--muted);font-size:12px">推荐课程</th>
          <th style="text-align:right;padding:10px;color:var(--muted);font-size:12px">学时</th>
        </tr></thead>
        <tbody>
        ${d.items.map((j) => `
          <tr style="border-top:1px solid var(--line)">
            <td style="padding:10px"><b>${esc(j.title)}</b><div class="tiny muted">${esc(j.company)} · ${esc(j.city)}</div></td>
            <td style="padding:10px">${j.requirements.map((r) => `<span class="tag line">${esc(r.code)} ${r.required}</span>`).join(" ")}</td>
            <td style="padding:10px">${(j.learning.courses || []).map((c) => `<a class="tag green" href="#/upload/view/${c.id}" style="text-decoration:none">${esc(c.title)}</a>`).join(" ") || '<span class="tiny muted">暂无匹配课程</span>'}</td>
            <td style="padding:10px;text-align:right"><b>${j.learning.hours || 0}</b></td>
          </tr>`).join("") || '<tr><td colspan="4"><div class="empty">还没有岗位</div></td></tr>'}
        </tbody>
      </table>
    </div>`;
}

/* ---------- 课程投稿（视频课 + PPT 课件） ---------- */
async function viewCourseSubmit() {
  const parts = location.hash.replace(/^#\/?/, "").split("?")[0].split("/");
  const sub = parts[1] || "course";
  const qs = new URLSearchParams(location.hash.split("?")[1] || "");
  if (sub === "new") return viewCourseEditor(+qs.get("course") || 0);
  if (sub === "edit") return viewCourseEditor(+parts[2] || 0, true);
  if (sub === "view") return viewCourseAdminView(+parts[2]);
  if (sub === "classroom") return viewClassroomAdmin(+parts[2]);
  if (sub === "videos") return viewVideoPublish();
  return viewCourseLibrary();
}

async function viewCourseLibrary() {
  const d = await api("/api/admin/courses");
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>课程投稿</h1>
      <p>课程库：查看已保存/已发布的课程，复用后改名重新发布，或新建课程</p></div>
      <div class="row" style="gap:8px;align-items:center">
        <a class="btn" href="#/upload/videos">视频发布</a>
        <a class="btn solid" href="#/upload/new">＋ 新建课程</a>
      </div></div>
    <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(300px,1fr))">
      ${d.items.map((c) => `
        <div class="card">
          <div class="between"><b>${esc(c.title)}</b>
            <span class="tag ${c.status === "已上架" ? "green" : "line"}">${esc(c.status)}</span></div>
          <div class="tiny muted" style="margin-top:4px">${esc(c.code)} · ${esc(c.domain)} · ${esc(c.kind)} · ${c.hours} 学时 · ${c.lessons} 课时</div>
          <div class="tiny muted">讲师：${esc(c.teacher || "未指定")}</div>
          <div class="row" style="gap:8px;margin-top:10px">
            <a class="btn sm" href="#/upload/view/${c.id}">查看</a>
            <a class="btn sm" href="#/upload/new?course=${c.id}">复用发布</a>
            <a class="btn sm" href="#/upload/edit/${c.id}">编辑课程</a>
          </div>
        </div>`).join("") || '<div class="empty">还没有课程，点右上角新建课程</div>'}
    </div>`;
}

async function viewCourseEditor(fromId, isEdit) {
  const d = await api("/api/admin/courses");
  const SB = {
    chapters: [{ title: "第一章", lessons: [] }],
    sel: { ci: 0, li: -1 },
  };
  const blank = () => ({ title: "", kind: "video", duration_min: 20,
    video_url: "", attachment_url: "", attachment_name: "", content: "",
    quiz: [], sandbox_task_id: "" });
  const cur = () => {
    const ch = SB.chapters[SB.sel.ci];
    const ls = ch && ch.lessons[SB.sel.li];
    return { ch, ls };
  };

  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/upload">← 返回课程库</a>
      <h1 style="margin-top:4px">${isEdit ? "编辑课程内容" : fromId ? "复用课程并发布" : "新建课程"}</h1>
      <p>${isEdit ? "直接修改这门课程的信息与课时；保存后重新进入审核" : "编辑课程信息与课时，发布后由管理员审核上架"}</p></div>
      <div class="row" style="gap:8px;align-items:center">
        <button class="btn" id="sb-preview">学生视角预览</button>
        <button class="btn solid" id="sb-publish">发布课程</button>
      </div></div>
    <div class="author">
      <aside class="author-left">
        <div class="card" style="padding:14px">
          <b class="small">课程信息</b>
          <div style="display:flex;flex-direction:column;gap:7px;margin-top:8px">
            <input class="input" id="sb-title" placeholder="课程标题（必填）">
            <input class="input" id="sb-subtitle" placeholder="副标题">
            <div class="row" style="gap:6px">
              <select class="select" id="sb-domain">${["系统","数据库","迁移","性能","AI","硬件"].map((x) => `<option>${x}</option>`).join("")}</select>
              <select class="select" id="sb-kind">${["理论","实验","理论+实验","项目","文档"].map((x) => `<option>${x}</option>`).join("")}</select>
              <select class="select" id="sb-level">${["入门","进阶","实战"].map((x) => `<option>${x}</option>`).join("")}</select>
            </div>
            <div class="row" style="gap:6px">
              <input class="input" id="sb-hours" type="number" value="20" title="学时" style="width:90px">
              <select class="select" id="sb-comp"><option value="">关联能力项（可选）</option>
                ${d.competencies.map((c) => `<option value="${esc(c.code)}">${esc(c.code)} ${esc(c.title)}</option>`).join("")}
              </select>
            </div>
            <textarea class="textarea" id="sb-summary" rows="2" placeholder="课程简介"></textarea>
            <button class="btn sm" id="sb-ai-cover">AI 帮写简介</button>
            <span ${isEdit ? 'style="display:none"' : ""}>
            <b class="small" style="margin-top:6px">面向班级（可选）</b>
            <div class="row" style="gap:6px">
              <input class="input" id="sb-class-name" placeholder="班级名称，如 鲲鹏迁移·2026 春季班">
              <select class="select" id="sb-class-kind" style="max-width:130px">
                <option value="campus">在校学生</option>
                <option value="social">社会学生</option>
              </select>
            </div>
            <div class="tiny muted">发布课程时自动创建并绑定该班级；不填只发布课程</div>
            </span>
          </div>
        </div>
        <div class="card" style="padding:14px;margin-top:12px">
          <div class="between"><b class="small">大纲</b>
            <div class="row" style="gap:6px">
              <button class="btn sm" id="sb-batch">批量上传 / AI 拆解</button>
              <button class="btn sm" id="sb-add-ch">+ 章</button>
            </div></div>
          <input type="file" id="sb-batch-input" multiple hidden accept="video/*,.ppt,.pptx,.pdf,.doc,.docx,.zip">
          <div id="sb-outline" style="margin-top:8px"></div>
        </div>
      </aside>
      <section class="author-right" id="sb-editor"></section>
    </div>`;

  const status = (el, msg) => { if (el) el.textContent = msg; };

  const redraw = () => {
    const box = $("#sb-outline");
    box.innerHTML = SB.chapters.map((ch, ci) => `
      <div style="margin-bottom:12px">
        <div class="between" style="cursor:pointer" data-ch="${ci}">
          <b class="small">${ci + 1}. ${esc(ch.title)}</b>
          <span class="row" style="gap:8px;align-items:center">
            <span class="tiny muted">${ch.lessons.length} 节</span>
            <button class="btn sm ghost" data-chpen="${ci}" title="重命名章节">✎</button>
            <button class="btn sm ghost" style="color:var(--red)" data-chdel="${ci}" title="删除章节">×</button>
          </span>
        </div>
        <div style="margin-top:6px">
          ${ch.lessons.map((ls, li) => `
            <div class="sb-item ${SB.sel.ci === ci && SB.sel.li === li ? "on" : ""}" data-ls="${ci}:${li}">
              <span class="tiny">${ls.kind === "video" ? "▶" : ls.kind === "doc" ? "📄" : ls.kind === "quiz" ? "✎" : "🧪"}</span>
              <span class="grow small">${esc(ls.title || "未命名课时")}</span>
              <button class="btn sm ghost" data-lspen="${ci}:${li}" title="重命名课时">✎</button>
              <button class="btn sm ghost" style="color:var(--red)" data-lsdel="${ci}:${li}" title="删除课时">×</button>
              ${(ls.video_url ? '<span class="tag red">视频</span>' : "")}
              ${(ls.attachment_url ? '<span class="tag green">文档</span>' : "")}
            </div>`).join("") || '<div class="tiny muted">还没有课时</div>'}
        </div>
        <button class="btn sm ghost" style="margin-top:6px" data-add="${ci}">+ 课时</button>
      </div>`).join("");
    $$("[data-ls]", box).forEach((el) => el.onclick = () => {
      const [ci, li] = el.dataset.ls.split(":").map(Number);
      SB.sel = { ci, li };
      redraw(); editor();
    });
    const renameDialog = (label, value, cb) => {
      const mask = document.createElement("div");
      mask.className = "modal-mask";
      mask.innerHTML = `
        <div class="modal">
          <div class="between" style="margin-bottom:10px">
            <b style="font-size:17px">重命名${esc(label)}</b>
            <button class="btn sm ghost" data-close>关闭</button>
          </div>
          <input class="input" id="rn-val" value="${esc(value)}">
          <div class="row" style="justify-content:flex-end;margin-top:12px">
            <button class="btn solid" id="rn-save">保存</button>
          </div>
        </div>`;
      document.body.appendChild(mask);
      const close = () => mask.remove();
      mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
      mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
      const inp = $("#rn-val", mask);
      inp.focus(); inp.select();
      $("#rn-save", mask).onclick = () => {
        const v = inp.value.trim();
        if (!v) { toast("名称不能为空", true); return; }
        cb(v); close(); redraw(); editor();
      };
      inp.onkeydown = (e) => { if (e.key === "Enter") $("#rn-save", mask).click(); };
    };
    $$("[data-chpen]", box).forEach((b) => b.onclick = (e) => {
      e.stopPropagation();
      const ci = +b.dataset.chpen;
      renameDialog("章节", SB.chapters[ci].title, (v) => { SB.chapters[ci].title = v; });
    });
    $$("[data-lspen]", box).forEach((b) => b.onclick = (e) => {
      e.stopPropagation();
      const [ci, li] = b.dataset.lspen.split(":").map(Number);
      renameDialog("课时", SB.chapters[ci].lessons[li].title, (v) => { SB.chapters[ci].lessons[li].title = v; });
    });
    const confirmDelete = (label, cb) => {
      const mask = document.createElement("div");
      mask.className = "modal-mask";
      mask.innerHTML = `
        <div class="modal">
          <b style="font-size:17px">删除${esc(label)}</b>
          <p class="small muted" style="margin:10px 0 16px">删除后不可恢复，确定继续吗？</p>
          <div class="row" style="justify-content:flex-end;gap:8px">
            <button class="btn" data-close>取消</button>
            <button class="btn solid" id="dl-yes" style="background:var(--red)">删除</button>
          </div>
        </div>`;
      document.body.appendChild(mask);
      const close = () => mask.remove();
      mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
      mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
      $("#dl-yes", mask).onclick = () => { close(); cb(); };
    };
    $$("[data-chdel]", box).forEach((b) => b.onclick = (e) => {
      e.stopPropagation();
      const ci = +b.dataset.chdel;
      confirmDelete(`章节「${SB.chapters[ci].title}」`, () => {
        SB.chapters.splice(ci, 1);
        if (SB.sel.ci === ci) SB.sel = { ci: 0, li: SB.chapters[0]?.lessons.length ? 0 : -1 };
        else if (SB.sel.ci > ci) SB.sel.ci -= 1;
        redraw(); editor();
      });
    });
    $$("[data-lsdel]", box).forEach((b) => b.onclick = (e) => {
      e.stopPropagation();
      const [ci, li] = b.dataset.lsdel.split(":").map(Number);
      confirmDelete(`课时「${SB.chapters[ci].lessons[li].title || "未命名课时"}」`, () => {
        SB.chapters[ci].lessons.splice(li, 1);
        if (SB.sel.ci === ci && SB.sel.li >= li) SB.sel.li = Math.max(-1, SB.sel.li - 1);
        redraw(); editor();
      });
    });
    $$("[data-add]", box).forEach((el) => el.onclick = () => {
      const ci = +el.dataset.add;
      SB.chapters[ci].lessons.push(blank());
      SB.sel = { ci, li: SB.chapters[ci].lessons.length - 1 };
      redraw(); editor();
    });
    $$("[data-ch]", box).forEach((el) => el.onclick = () => {
      const ci = +el.dataset.ch;
      SB.sel = { ci, li: SB.chapters[ci].lessons.length ? 0 : -1 };
      redraw(); editor();
    });
  };

  const editor = () => {
    const box = $("#sb-editor");
    const { ch, ls } = cur();
    if (!ch || !ls) {
      box.innerHTML = `<div class="card"><div class="empty">左侧点「+ 课时」开始添加；可发视频、文档，或两者一起发</div></div>`;
      return;
    }
    box.innerHTML = `
      <div class="card">
        <div class="between">
          <b>${esc(ch.title)} · 第 ${SB.sel.li + 1} 节</b>
          <div class="row" style="gap:6px">
            <span class="tiny muted" id="sb-up-status"></span>
            <button class="btn sm ghost" id="sb-del">删除课时</button>
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
          <input class="input" id="sb-l-title" value="${esc(ls.title)}" placeholder="课时标题（必填）">
          <div class="row" style="gap:6px">
            <select class="select" id="sb-l-kind" style="max-width:130px">
              ${[["video","视频"],["doc","文档"],["lab","实验"],["quiz","测验"],["code","代码作业"]].map(([v, t]) => `<option value="${v}" ${ls.kind === v ? "selected" : ""}>${t}</option>`).join("")}
            </select>
            <input class="input" id="sb-l-dur" type="number" value="${ls.duration_min}" title="分钟" style="width:100px">
            <span class="tiny muted" style="align-self:center">分钟</span>
          </div>
          <div id="sb-extra"></div>
          <div class="row" style="gap:8px;align-items:center;flex-wrap:wrap">
            <label class="btn sm solid" style="cursor:pointer">＋ 上传视频 / 文档
              <input type="file" id="sb-f-any" accept="video/*,.ppt,.pptx,.pdf" hidden></label>
            <button class="btn sm" id="sb-link">＋ 添加链接</button>
            <span class="tiny muted">视频、文档不是必填；上传后会显示在内容区上方</span>
          </div>
          <div class="sb-chips">
            ${ls.video_url ? `<span class="sb-chip">🎬 视频 <a href="${esc(ls.video_url)}" target="_blank">查看</a><button data-rm-video title="移除">×</button></span>` : ""}
            ${ls.attachment_url ? `<span class="sb-chip">📄 ${esc(ls.attachment_name || "文档")} <a href="${esc(ls.attachment_url)}" target="_blank">查看</a> <a href="${esc(ls.attachment_url)}" download="${esc(ls.attachment_name || '')}">下载</a><button data-rm-doc title="移除">×</button></span>` : ""}
          </div>
          <div class="sb-drop" id="sb-drop">拖拽视频 / 文档到这里上传，也可以点上方按钮选择文件</div>
          <textarea class="textarea" id="sb-l-content" rows="16" style="min-height:360px" placeholder="课程内容：讲义、要点、任务说明；上传的视频/文档已放在上方">${esc(ls.content)}</textarea>
        </div>
      </div>`;
    const bind = (id, key, isNum) => {
      const el = $("#" + id);
      if (!el) return;
      el.oninput = () => { ls[key] = isNum ? (+el.value || 0) : el.value.trim(); redraw(); };
    };
    bind("sb-l-title", "title");
    bind("sb-l-dur", "duration_min", true);
    bind("sb-l-content", "content");
    $("#sb-l-kind").onchange = (e) => { ls.kind = e.target.value; redraw(); renderExtra(); };
    const renderExtra = () => {
      const box = $("#sb-extra");
      if (!box) return;
      if (ls.kind === "quiz") {
        if (!Array.isArray(ls.quiz)) ls.quiz = [];
        box.innerHTML = `<div class="card tight" style="background:#fafafa">
          <div class="between"><b class="small">随堂习题</b><button class="btn sm" id="qz-add">＋ 添加题目</button></div>
          <div id="qz-list">${ls.quiz.map((q, i) => `
            <div class="card tight" style="margin-top:8px;background:#fff">
              <div class="between"><b class="tiny muted">第 ${i + 1} 题</b><button class="btn sm ghost" data-qdel="${i}">删除</button></div>
              <input class="input" style="margin-top:6px" data-qstem="${i}" value="${esc(q.stem)}" placeholder="题干">
              ${[0, 1, 2, 3].map((oi) => `<div class="row" style="gap:6px;margin-top:6px;align-items:center"><span class="tiny muted">${String.fromCharCode(65 + oi)}</span>
                <input class="input" data-qopt="${i}-${oi}" value="${esc(q.options[oi] || "")}" placeholder="选项 ${String.fromCharCode(65 + oi)}"></div>`).join("")}
              <div class="row" style="gap:6px;margin-top:6px;align-items:center">
                <span class="tiny muted">正确答案</span>
                <select class="select" data-qans="${i}" style="max-width:90px">${[0, 1, 2, 3].map((k) => `<option value="${k}" ${q.answer === k ? "selected" : ""}>${String.fromCharCode(65 + k)}</option>`).join("")}</select>
              </div>
            </div>`).join("") || '<div class="tiny muted" style="margin-top:6px">还没有题目</div>'}</div>
        </div>`;
        $("#qz-add", box).onclick = () => { ls.quiz.push({ stem: "", options: ["", "", "", ""], answer: 0 }); renderExtra(); };
        $$("[data-qdel]", box).forEach((b) => b.onclick = () => { ls.quiz.splice(+b.dataset.qdel, 1); renderExtra(); });
        $$("[data-qstem]", box).forEach((el) => el.oninput = () => { ls.quiz[+el.dataset.qstem].stem = el.value; });
        $$("[data-qopt]", box).forEach((el) => el.oninput = () => {
          const [qi, oi] = el.dataset.qopt.split("-").map(Number);
          ls.quiz[qi].options[oi] = el.value;
        });
        $$("[data-qans]", box).forEach((el) => el.onchange = () => { ls.quiz[+el.dataset.qans].answer = +el.value; });
      } else if (ls.kind === "code") {
        box.innerHTML = `<div class="card tight" style="background:#fafafa">
          <b class="small">代码作业 · 选择沙盒任务</b>
          <select class="select" id="sbx-task" style="margin-top:8px"><option value="">加载中…</option></select>
        </div>`;
        api("/api/sandbox/tasks").then((r) => {
          const sel = $("#sbx-task", box);
          sel.innerHTML = '<option value="">选择沙盒任务</option>' + r.items.map((t) => `<option value="${t.id}" ${ls.sandbox_task_id === t.id ? "selected" : ""}>${esc(t.title)} · ${t.lang}</option>`).join("");
          sel.onchange = () => { ls.sandbox_task_id = sel.value; };
        }).catch(() => {});
      } else {
        box.innerHTML = "";
      }
    };
    renderExtra();
    $$("[data-rm-video]").forEach((b) => b.onclick = () => { ls.video_url = ""; redraw(); editor(); });
    $$("[data-rm-doc]").forEach((b) => b.onclick = () => { ls.attachment_url = ""; ls.attachment_name = ""; redraw(); editor(); });
    const coverBtn = $("#sb-ai-cover");
    if (coverBtn) coverBtn.onclick = async () => {
      try {
        const g = await api("/api/admin/ai/course-cover", { method: "POST", body: {
          title: $("#sb-title").value.trim() || "课程",
          domain: $("#sb-domain").value, level: $("#sb-level").value } });
        $("#sb-subtitle").value = g.subtitle;
        $("#sb-subtitle").dispatchEvent(new Event("input"));
        $("#sb-summary").value = g.summary;
        $("#sb-summary").dispatchEvent(new Event("input"));
        toast("已生成课程简介，可继续修改");
      } catch (e) { toast(e.message, true); }
    };
    $("#sb-link").onclick = () => {
      const mask = document.createElement("div");
      mask.className = "modal-mask";
      mask.innerHTML = `
        <div class="modal">
          <div class="between" style="margin-bottom:10px">
            <b style="font-size:17px">添加视频 / 文档链接</b>
            <button class="btn sm ghost" data-close>关闭</button>
          </div>
          <div style="display:flex;flex-direction:column;gap:10px">
            <input class="input" id="lk-url" placeholder="https://…">
            <select class="select" id="lk-kind">
              <option value="auto">自动识别类型</option>
              <option value="video">作为视频</option>
              <option value="doc">作为文档</option>
            </select>
            <div class="row" style="justify-content:flex-end">
              <button class="btn solid" id="lk-save">确定</button>
            </div>
          </div>
        </div>`;
      document.body.appendChild(mask);
      const close = () => mask.remove();
      mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
      mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
      $("#lk-url", mask).focus();
      $("#lk-save", mask).onclick = () => {
        const u = $("#lk-url", mask).value.trim();
        if (!u) { toast("请填写链接", true); return; }
        if (!/^https?:\/\//.test(u)) { toast("请输入 http(s) 链接", true); return; }
        const choice = $("#lk-kind", mask).value;
        const isDoc = choice === "doc" || (choice === "auto" && /\.(pdf|ppt|pptx)(\?|$)/i.test(u));
        if (isDoc) { ls.attachment_url = u; ls.attachment_name = "链接文档"; }
        else { ls.video_url = u; }
        close();
        redraw(); editor();
      };
    };
    $("#sb-del").onclick = () => {
      ch.lessons.splice(SB.sel.li, 1);
      SB.sel.li = ch.lessons.length ? Math.max(0, SB.sel.li - 1) : -1;
      redraw(); editor();
    };
    const upload = async (file) => {
      status($("#sb-up-status"), "上传中…");
      const fd = new FormData(); fd.append("file", file);
      const r = await fetch("/api/uploads", { method: "POST", headers: { Authorization: "Bearer " + A.token }, body: fd });
      const j = await r.json();
      if (!r.ok) { status($("#sb-up-status"), j.detail || "上传失败"); return; }
      const isVideo = /^video\//.test(file.type) || /\.(mp4|mov|webm|mkv)$/i.test(file.name);
      if (isVideo) { ls.video_url = j.url; if (ls.kind === "doc") ls.kind = "video"; }
      else { ls.attachment_url = j.url; ls.attachment_name = j.name; }
      status($("#sb-up-status"), "已上传");
      redraw(); editor();
    };
    $("#sb-f-any").onchange = (e) => { const f = e.target.files[0]; if (f) upload(f); };
    const drop = $("#sb-drop");
    if (drop) {
      drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); };
      drop.ondragleave = () => drop.classList.remove("over");
      drop.ondrop = async (e) => {
        e.preventDefault(); drop.classList.remove("over");
        const files = [...(e.dataTransfer.files || [])];
        if (!files.length) return;
        for (const f of files) await upload(f);
        toast("已上传 " + files.length + " 个文件");
      };
    }
  };

  $("#sb-add-ch").onclick = () => {
    SB.chapters.push({ title: "第" + (SB.chapters.length + 1) + "章", lessons: [] });
    SB.sel = { ci: SB.chapters.length - 1, li: -1 };
    redraw(); editor();
  };

  if (fromId) {
    (async () => {
      try {
        const c = await api("/api/admin/courses/" + fromId);
        $("#sb-title").value = isEdit ? c.title : c.title + "（副本）";
        $("#sb-subtitle").value = c.subtitle || "";
        $("#sb-summary").value = c.summary || "";
        $("#sb-hours").value = c.hours || 20;
        SB.chapters = c.chapters.length
          ? c.chapters.map((ch) => ({ title: ch.title, lessons: ch.lessons.map((l) => ({
              ...l,
              quiz: (() => { try { return l.quiz_json ? (JSON.parse(l.quiz_json).questions || []) : []; } catch (e) { return []; } })(),
              sandbox_task_id: l.sandbox_task_id || "" })) }))
          : [{ title: "第一章", lessons: [] }];
        SB.sel = { ci: 0, li: SB.chapters[0].lessons.length ? 0 : -1 };
        redraw(); editor();
        toast(isEdit ? "已载入课程，可直接修改" : "已载入课程结构，可改名后重新发布");
      } catch (err) { toast(err.message, true); }
    })();
  }
  const coverOuter = $("#sb-ai-cover");
  if (coverOuter) coverOuter.onclick = async () => {
    try {
      const g = await api("/api/admin/ai/course-cover", { method: "POST", body: {
        title: $("#sb-title").value.trim() || "课程",
        domain: $("#sb-domain").value, level: $("#sb-level").value } });
      $("#sb-subtitle").value = g.subtitle;
      $("#sb-subtitle").dispatchEvent(new Event("input"));
      $("#sb-summary").value = g.summary;
      $("#sb-summary").dispatchEvent(new Event("input"));
      toast("已生成课程简介，可继续修改");
    } catch (e) { toast(e.message, true); }
  };
  $("#sb-preview").onclick = () => coursePreviewModal(SB);
  $("#sb-batch").onclick = () => {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">批量上传 / AI 拆解</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <p class="small muted" style="margin:0 0 12px">上传多个视频/文档会自动生成课时；也可以让 AI 直接拆出章节课时结构。</p>
        <div style="display:flex;flex-direction:column;gap:8px">
          <button class="btn solid" id="bm-files">选择多个文件上传</button>
          <button class="btn" id="bm-ai">AI 拆解课程结构</button>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
    $("#bm-files", mask).onclick = () => { close(); $("#sb-batch-input").click(); };
    $("#bm-ai", mask).onclick = () => { close(); aiSplitModal(SB, redraw, editor); };
  };
  $("#sb-batch-input").onchange = async (e) => {
    const files = [...e.target.files];
    if (!files.length) return;
    const cur = SB.chapters[SB.sel.ci] || SB.chapters[0];
    const chapterOf = (name) => {
      const m = name.match(/第\s*([一二三四五六七八九十0-9]+)\s*章/);
      if (m) return "第" + m[1] + "章";
      if (/(总纲|大纲|指南|资料|手册|汇总)/.test(name)) return "课程资源";
      const n = name.match(/(?:^|[_-])(\d{1,2})[_-]/);
      if (n) return "第" + n[1] + "章";
      return "课程资源";
    };
    const formatDoc = (text) => {
      const heads = /^(学习目标|课程信息|章节安排|考核方式|常见问题|实验[一二三四五六七八九十\d]+|第[一二三四五六七八九十\d]+章|\d+(\.\d+)+\s*)/;
      const out = [];
      for (const raw of (text || "").split(/\r?\n/)) {
        const line = raw.trim();
        if (!line) { out.push(""); continue; }
        if (heads.test(line) && line.length < 40) {
          out.push(""); out.push("## " + line); out.push("");
        } else if (/^[-·•]\s+/.test(line)) {
          out.push(line.replace(/^[-·•]\s+/, "- "));
        } else {
          out.push(line);
        }
      }
      return out.join("\n").replace(/\n{3,}/g, "\n\n");
    };
    const splitSections = (text) => {
      const lines = String(text || "").split("\n");
      const pre = [];
      const sections = [];
      let cur = null;
      const sectionTitle = (line) => {
        const m = line.match(/^#{2,6}\s+(.*)$/);
        if (!m) return null;
        const t = m[1].trim();
        if (/^第\s*[一二三四五六七八九十0-9]+\s*章/.test(t)) return null;
        if (/^\d+(\.\d+)+\s*/.test(t)) return t;
        if (/^(实验|任务)[一二三四五六七八九十0-9]+/.test(t)) return t;
        if (/^[一二三四五六七八九十]+[、.]\s*/.test(t)) return t;
        return null;
      };
      for (const line of lines) {
        const title = sectionTitle(line);
        if (title) {
          cur = { title, lines: [line] };
          sections.push(cur);
        } else if (cur) {
          cur.lines.push(line);
        } else {
          pre.push(line);
        }
      }
      if (!sections.length) return [];
      if (pre.filter((x) => x.trim()).length) {
        sections[0].lines = pre.concat([""], sections[0].lines);
      }
      return sections.map((x) => ({ title: x.title, content: x.lines.join("\n") }));
    };
    for (const f of files) {
      const fd = new FormData(); fd.append("file", f);
      const r = await fetch("/api/uploads", { method: "POST", headers: { Authorization: "Bearer " + A.token }, body: fd });
      const j = await r.json();
      if (!r.ok) { toast("上传失败：" + f.name, true); continue; }
      const isVideo = /^video\//.test(f.type) || /\.(mp4|mov|webm|mkv)$/i.test(f.name);
      const base = f.name.replace(/\.[^.]+$/, "");
      let content = "";
      if (!isVideo && /\.(docx|pptx)$/i.test(f.name)) {
        try {
          const p = await api("/api/admin/parse-doc", { method: "POST", body: { url: j.url } });
          content = formatDoc(p.text || "");
          if (p.note) toast(f.name + "：" + p.note);
        } catch (err) {}
      }
      let lessonTitle = base;
      if (content) {
        const firstLine = content.split("\n").map((x) => x.replace(/^#{1,6}\s*/, "").trim()).find(Boolean);
        if (firstLine && firstLine.length >= 4 && firstLine.length <= 40) lessonTitle = firstLine;
      }
      let chTitle = isVideo ? cur.title : chapterOf(base);
      if (!isVideo && chTitle === "课程资源" && content) {
        const mm = content.match(/第\s*([一二三四五六七八九十0-9]+)\s*章/);
        if (mm) chTitle = "第" + mm[1] + "章";
      }
      let ch = isVideo ? cur : SB.chapters.find((x) => x.title === chTitle);
      if (!ch) {
        ch = { title: chTitle, lessons: [] };
        SB.chapters.push(ch);
      }
      if (!isVideo && content) {
        const parts = splitSections(content);
        if (parts.length) {
          parts.forEach((part, idx) => {
            ch.lessons.push({ title: part.title, kind: "doc", duration_min: 10,
              video_url: "", attachment_url: idx === 0 ? j.url : "",
              attachment_name: idx === 0 ? (j.name || f.name) : "",
              content: part.content.slice(0, 20000) });
          });
          continue;
        }
      }
      ch.lessons.push({ title: lessonTitle, kind: isVideo ? "video" : "doc",
        duration_min: isVideo ? 20 : 10,
        video_url: isVideo ? j.url : "", attachment_url: isVideo ? "" : j.url,
        attachment_name: isVideo ? "" : (j.name || f.name),
        content: content.slice(0, 20000) });
    }
    const cnNum = { "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10 };
    const chIndex = (t) => {
      if (t === "课程资源") return 999;
      const m = String(t).match(/第\s*([一二三四五六七八九十0-9]+)\s*章/);
      if (!m) return 500;
      return /^\d+$/.test(m[1]) ? +m[1] : (cnNum[m[1]] || 500);
    };
    SB.chapters.sort((a, b) => chIndex(a.title) - chIndex(b.title));
    toast(`已上传 ${files.length} 个文件，自动整理为 ${SB.chapters.length} 个章节（课程资源放最后）`);
    const last = SB.chapters[SB.chapters.length - 1];
    SB.sel = { ci: SB.chapters.length - 1, li: Math.max(0, last.lessons.length - 1) };
    redraw(); editor();
    e.target.value = "";
  };

  $("#sb-publish").onclick = async () => {
    const title = $("#sb-title").value.trim();
    if (!title) { toast("请填写课程标题", true); return; }
    const chapters = SB.chapters
      .map((ch) => ({ title: ch.title, subtitle: "",
        lessons: ch.lessons.filter((ls) => ls.title.trim()).map((ls) => ({
          ...ls,
          quiz_json: ls.kind === "quiz" && Array.isArray(ls.quiz) && ls.quiz.length
            ? JSON.stringify({ questions: ls.quiz }) : "",
          sandbox_task_id: ls.kind === "code" ? (ls.sandbox_task_id || "") : "" })) }))
      .filter((ch) => ch.lessons.length);
    if (!chapters.length) { toast("至少添加一个课时", true); return; }
    const comp = $("#sb-comp").value;
    try {
      const payload = {
        title, subtitle: $("#sb-subtitle").value.trim(),
        domain: $("#sb-domain").value, kind: $("#sb-kind").value,
        course_level: $("#sb-level").value, hours: +$("#sb-hours").value || 20,
        summary: $("#sb-summary").value.trim(),
        competencies: comp ? [{ code: comp, weight: 20 }] : [],
        chapters,
      };
      const r = isEdit
        ? await api(`/api/admin/courses/${fromId}`, { method: "PUT", body: payload })
        : await api("/api/admin/courses", { method: "POST", body: payload });
      if (isEdit) {
        toast("课程已保存，重新进入待审核");
        location.hash = "#/upload/view/" + fromId;
        route();
        return;
      }
      const className = $("#sb-class-name").value.trim();
      if (className) {
        await api("/api/admin/classes", { method: "POST", body: {
          name: className, kind: $("#sb-class-kind").value, course_id: r.id } });
        toast("课程已提交（待审核），班级已创建并绑定");
      } else {
        toast("课程已提交：" + (r.title || title) + "（待审核）");
      }
      route();
    } catch (e) { toast(e.message, true); }
  };

  redraw(); editor();
}

/* ---------- 学员看板 ---------- */
async function viewStudents() {
  const d = await api("/api/admin/students");
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>学员能力看板</h1>
      <p>平均分按 18 个能力项计算；熟练指出分值 ≥70 的能力项</p></div></div>
    <div class="card">
      <table style="width:100%;border-collapse:collapse;font-size:13.5px">
        <thead><tr>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">学员</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">院校</th>
          <th style="text-align:right;padding:8px 10px;color:var(--muted);font-size:12px">平均分</th>
          <th style="text-align:right;padding:8px 10px;color:var(--muted);font-size:12px">熟练项</th>
          <th style="text-align:right;padding:8px 10px;color:var(--muted);font-size:12px">完成课程</th>
          <th style="text-align:right;padding:8px 10px;color:var(--muted);font-size:12px">徽章</th>
          <th style="text-align:right;padding:8px 10px;color:var(--muted);font-size:12px">积分</th>
        </tr></thead>
        <tbody>
        ${d.items.map((s) => `
          <tr style="border-top:1px solid var(--line)">
            <td style="padding:10px"><b>${esc(s.name)}</b><div class="tiny muted">${esc(s.username)}</div></td>
            <td style="padding:10px" class="small">${esc(s.school || "-")}<div class="tiny muted">${esc(s.major || "")}</div></td>
            <td style="padding:10px;text-align:right"><b>${s.avg_score}</b></td>
            <td style="padding:10px;text-align:right">${s.strong}</td>
            <td style="padding:10px;text-align:right">${s.finished}</td>
            <td style="padding:10px;text-align:right">${s.badges}</td>
            <td style="padding:10px;text-align:right" class="muted">${s.points}</td>
          </tr>`).join("") || '<tr><td colspan="7"><div class="empty">暂无学员</div></td></tr>'}
        </tbody>
      </table>
    </div>
    <div class="card" style="margin-top:16px">
      <b class="small">教师认定证据</b>
      <p class="small muted" style="margin:4px 0 10px">用于实验/项目等无法自动判定的能力，认定后计入学员能力分</p>
      <div class="grid g4" style="align-items:end">
        <div class="field"><label>学员账号</label><input class="input" id="e-user" placeholder="student01"></div>
        <div class="field"><label>能力编码</label><input class="input" id="e-code" placeholder="KP-PERF-03"></div>
        <div class="field"><label>认定分值</label><input class="input" id="e-weight" type="number" value="20" min="1" max="100"></div>
        <button class="btn solid" id="e-go">认定</button>
      </div>
    </div>`;
  $("#e-go").onclick = async () => {
    try {
      const r = await api("/api/admin/evidence", { method: "POST", body: {
        username: $("#e-user").value.trim(), competency_code: $("#e-code").value.trim(),
        weight: +$("#e-weight").value || 20, note: "教学端认定" } });
      toast("已认定" + (r.badges.length ? "，触发徽章 " + r.badges.map((b) => b.milestone).join("、") : ""));
      route();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------- 投递 ---------- */
async function viewApps() {
  const d = await api("/api/admin/applications");
  const flow = ["已投递", "已查看", "面试中", "已录用", "未通过"];
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>投递管理</h1>
      <p>结合学员能力数据，看每位面试者与岗位的契合度、能力差距与建议课程</p></div></div>
    <div class="card">
      <table style="width:100%;border-collapse:collapse;font-size:13.5px">
        <thead><tr>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">候选人</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">岗位</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px;width:150px">契合度</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">能力差距</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">建议课程</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">时间</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">状态</th>
        </tr></thead>
        <tbody>
        ${d.items.map((a) => `
          <tr style="border-top:1px solid var(--line);cursor:pointer" data-cand="${a.id}">
            <td style="padding:10px"><b>${esc(a.candidate)}</b><div class="tiny muted">${esc(a.school || "")} ${esc(a.major || "")}</div></td>
            <td style="padding:10px" class="small">${esc(a.job)}<div class="tiny muted">${esc(a.match_snapshot || "")}</div></td>
            <td style="padding:10px">
              <div class="between"><b>${a.match}%</b><span class="tiny muted">${a.satisfied}/${a.required} 项</span></div>
              <div style="height:6px;background:#f0f0f0;border-radius:3px;margin-top:4px;overflow:hidden">
                <div style="height:100%;width:${a.match}%;background:${a.match >= 70 ? "#1f9d55" : a.match >= 40 ? "#d69e2e" : "#c7000b"}"></div>
              </div>
            </td>
            <td style="padding:10px">${a.gaps.slice(0, 3).map((g) => `<span class="tag ${g.status === "接近" ? "line" : "red"}">${esc(g.code)} ${g.have}/${g.required}</span>`).join(" ") || '<span class="tag green">全部达标</span>'}</td>
            <td style="padding:10px">${a.courses.map((c) => `<div class="tiny">${esc(c.title)}</div>`).join("") || '<span class="tiny muted">暂无</span>'}</td>
            <td style="padding:10px" class="small muted">${esc(a.created_at)}</td>
            <td style="padding:10px">
              <select class="select" data-app="${a.id}" style="padding:5px 8px;font-size:12.5px;width:110px">
                ${flow.map((s) => `<option ${s === a.status ? "selected" : ""}>${s}</option>`).join("")}
              </select>
            </td>
          </tr>`).join("") || '<tr><td colspan="7"><div class="empty">暂无投递</div></td></tr>'}
        </tbody>
      </table>
    </div>`;

  $$("[data-cand]").forEach((tr) => tr.onclick = (e) => {
    if (e.target.closest("[data-app]")) return;
    const a = d.items.find((x) => x.id === +tr.dataset.cand);
    if (!a) return;
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal wide">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">${esc(a.candidate)} · ${esc(a.job)}</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <div class="row" style="gap:10px;align-items:center;margin-bottom:12px">
          <span class="tag ${a.match >= 70 ? "green" : a.match >= 40 ? "line" : "red"}">契合度 ${a.match}%</span>
          <span class="tiny muted">满足 ${a.satisfied}/${a.required} 项，缺 ${a.missing} 项</span>
          <a class="btn sm" href="#/students">查看学员看板</a>
        </div>
        ${a.requirements.map((r) => `
          <div style="margin-bottom:8px">
            <div class="between"><span class="small">${esc(r.code)} ${esc(r.title)}</span>
              <span class="tiny ${r.status === "已具备" ? "muted" : ""}">${r.have} / ${r.required} · <b style="color:${r.status === "已具备" ? "#1f9d55" : r.status === "接近" ? "#d69e2e" : "#c7000b"}">${r.status}</b></span></div>
            <div style="height:5px;background:#f0f0f0;border-radius:3px;margin-top:4px;overflow:hidden">
              <div style="height:100%;width:${Math.min(100, r.have)}%;background:${r.status === "已具备" ? "#1f9d55" : r.status === "接近" ? "#d69e2e" : "#c7000b"}"></div>
            </div>
          </div>`).join("") || '<div class="empty">该岗位没有能力要求</div>'}
        <div class="card tight" style="margin-top:10px;background:#fafafa">
          <b class="small">建议补齐课程</b>
          ${a.courses.map((c) => `<div class="small" style="margin-top:4px">📘 ${esc(c.title)} · ${c.hours} 学时</div>`).join("") || '<div class="small muted" style="margin-top:4px">暂无</div>'}
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (ev) => { if (ev.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
  });

  $$("[data-app]").forEach((sel) => sel.onchange = async () => {
    try {
      await api("/api/admin/applications/" + sel.dataset.app, { method: "PATCH",
        body: { status: sel.value } });
      toast("状态已更新为「" + sel.value + "」");
    } catch (e) { toast(e.message, true); }
  });
}

window.addEventListener("hashchange", () => { if (A.user) route(); });
(async function boot() {
  if (!A.token) return gate();
  try {
    const me = await api("/api/auth/me");
    if (me.role === "student") return gate(false, "该账号是学生账号，请从学习端登录");
    A.user = me; layout();
  } catch (e) {
    gate(e.status === 401, e.status === 401 ? "" : (e.message || ""));
  }
})();

function coursePreviewModal(SB) {
  const total = SB.chapters.reduce((n, ch) => n + ch.lessons.length, 0);
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:18px">学生视角预览</b>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <div class="card tight" style="margin-bottom:12px">
        <b style="font-size:17px">${esc($("#sb-title").value || "未命名课程")}</b>
        <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap">
          <span class="tag red">${esc($("#sb-domain").value)}</span>
          <span class="tag line">${esc($("#sb-kind").value)}</span>
          <span class="tag line">${esc($("#sb-level").value)}</span>
          <span class="tag line">${esc($("#sb-hours").value)} 学时</span>
          <span class="tag line">${total} 个课时</span>
        </div>
        <p class="small muted" style="margin:8px 0 0">${esc($("#sb-summary").value || "暂无课程简介")}</p>
      </div>
      ${SB.chapters.map((ch, ci) => `
        <div class="card tight" style="margin-bottom:10px">
          <div class="between"><b>第 ${ci + 1} 章 · ${esc(ch.title)}</b>
            <span class="tiny muted">${ch.lessons.length} 节</span></div>
          <div style="margin-top:6px">
            ${ch.lessons.map((ls, li) => `
              <div class="row" style="padding:7px 0;border-bottom:1px solid #f2f2f2">
                <span class="tag line">${ls.kind === "doc" ? "文档" : ls.kind === "quiz" ? "自测" : ls.kind === "lab" ? "实验" : "视频"}</span>
                <span class="grow small">${esc(ls.title || "未命名课时")}</span>
                ${ls.video_url ? '<span class="tag red">视频</span>' : ""}
                ${ls.attachment_url ? '<span class="tag green">文档</span>' : ""}
                <span class="tiny muted">${ls.duration_min || 0} 分钟</span>
              </div>`).join("") || '<div class="small muted">还没有课时</div>'}
          </div>
        </div>`).join("")}
      <div class="tiny muted" style="margin-top:8px">这是学生将看到的课程结构；发布前可返回修改。</div>
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
}

/* ---------- 课程投稿 · 作业库 ---------- */
async function viewAssignments(preClass) {
  const qs = new URLSearchParams(location.hash.split("?")[1] || "");
  preClass = preClass || qs.get("class");
  const d = await api("/api/admin/assignments");
  const st = await api("/api/sandbox/tasks");
  const cls = d.classes;
  const defaultCls = +preClass || (cls[0] ? cls[0].id : 0);
  const publishBtns = (aid) => cls.length
    ? `<select class="select" id="ap-cls-${aid}" style="max-width:150px">${cls.map((c) => `<option value="${c.id}" ${c.id === defaultCls ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select>
       <button class="btn sm solid" data-pub="${aid}">发布到班级</button>`
    : '<span class="tiny muted">还没有班级</span>';
  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/classes">← 返回班级管理</a>
      <h1 style="margin-top:4px">作业库</h1>
      <p>查看保存过的作业，选择班级后发布；也可以新建作业</p></div>
      <div class="row" style="gap:8px;align-items:center">
        <button class="btn solid" id="as-new">＋ 新建作业</button>
      </div></div>
    <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr))">
      ${d.items.map((a) => `
        <div class="card">
          <div class="between"><b>${esc(a.title)}</b>
            <span class="row" style="gap:6px">
              <span class="tag ${a.kind === "code" ? "red" : "line"}">${a.kind === "code" ? "编程作业" : "文件作业"}</span>
              <span class="tiny muted">${a.points || 0} 积分</span></span></div>
          <div class="tiny muted" style="margin-top:4px">${a.due_date ? "建议截止 " + esc(a.due_date) : "无截止日期"} · 创建于 ${esc(a.created_at)}</div>
          ${a.description ? `<div class="small muted" style="margin:6px 0">${esc(a.description)}</div>` : ""}
          <div class="row" style="gap:8px;margin-top:10px;flex-wrap:wrap">
            <button class="btn sm" data-view="${a.id}">查看</button>
            <button class="btn sm" data-subs="${a.id}">提交 ${a.submissions || 0}</button>
            ${publishBtns(a.id)}
          </div>
        </div>`).join("") || '<div class="empty">作业库还是空的，点右上角新建作业</div>'}
    </div>`;
  const find = (id) => d.items.find((x) => x.id === id);
  $$("[data-pub]").forEach((b) => b.onclick = async () => {
    const aid = +b.dataset.pub;
    const sel = document.querySelector(`#ap-cls-${aid}`);
    try {
      await api(`/api/admin/assignments/${aid}/publish`, { method: "POST", body: { class_id: +sel.value } });
      toast("作业已发布到班级，学员会在学习提醒里收到");
    } catch (e) { toast(e.message, true); }
  });
  $$("[data-subs]").forEach((b) => b.onclick = async () => {
    const aid = +b.dataset.subs;
    try {
      const subs = await api(`/api/admin/assignments/${aid}/submissions`);
      const mask = document.createElement("div");
      mask.className = "modal-mask";
      mask.innerHTML = `
        <div class="modal wide">
          <div class="between" style="margin-bottom:10px">
            <b style="font-size:17px">作业提交（${subs.items.length}）</b>
            <button class="btn sm ghost" data-close>关闭</button>
          </div>
          ${subs.items.map((x) => `<div style="padding:9px 0;border-bottom:1px solid #f2f2f2">
            <div class="between"><b class="small">${esc(x.student)}</b><span class="tiny muted">${esc(x.created_at)}</span></div>
            <div class="tiny muted">${esc(x.task)}</div>
            ${x.content ? `<div class="small" style="margin-top:3px">${esc(x.content)}</div>` : ""}
            ${x.code ? `<pre class="tiny" style="margin-top:4px;background:#111;color:#0f0;padding:8px;border-radius:6px;max-height:140px;overflow:auto">${esc(x.code)}</pre>` : ""}
            ${x.attachment_url ? `<a class="tiny" href="${esc(x.attachment_url)}" target="_blank" download="${esc(x.attachment_name || '')}">📎 ${esc(x.attachment_name || "附件")}（下载）</a>` : ""}
          </div>`).join("") || '<div class="empty">还没有学生提交</div>'}
        </div>`;
      document.body.appendChild(mask);
      const close = () => mask.remove();
      mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
      mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    } catch (e) { toast(e.message, true); }
  });
  $$("[data-view]").forEach((b) => b.onclick = () => {
    const a = find(+b.dataset.view);
    if (!a) return;
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">${esc(a.title)}</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <div class="tiny muted">${a.due_date ? "建议截止 " + esc(a.due_date) : "无截止日期"} · ${a.points || 0} 积分</div>
        <p class="small" style="margin:10px 0;white-space:pre-wrap">${esc(a.description || "暂无说明")}</p>
        <div class="row" style="gap:8px;justify-content:flex-end">
          <button class="btn" data-close>取消</button>
          <button class="btn solid" id="as-modal-pub">发布到班级</button>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    $("#as-modal-pub", mask).onclick = async () => {
      if (!cls.length) { toast("还没有班级", true); return; }
      try {
        await api(`/api/admin/assignments/${a.id}/publish`, { method: "POST", body: { class_id: defaultCls } });
        close();
        toast("已发布到班级");
      } catch (e) { toast(e.message, true); }
    };
  });
  $("#as-new").onclick = () => {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">新建作业</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <div style="display:flex;flex-direction:column;gap:10px">
          <input class="input" id="as2-title" placeholder="作业标题，如 第 4 周实验提交">
          <select class="select" id="as2-kind">
            <option value="file">文件作业（文字 / 附件）</option>
            <option value="code">编程作业（沙盒环境）</option>
          </select>
          <select class="select" id="as2-sandbox" style="display:none">
            <option value="">选择沙盒任务</option>
            ${st.items.map((t) => `<option value="${t.id}">${esc(t.title)} · ${t.lang}</option>`).join("")}
          </select>
          <textarea class="textarea" id="as2-desc" rows="3" placeholder="具体要求"></textarea>
          <div class="row" style="gap:8px">
            <input class="input" id="as2-due" type="date" style="flex:1">
            <input class="input" id="as2-points" type="number" value="10" style="width:90px">
          </div>
          <button class="btn solid" id="as2-save">保存到作业库</button>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    $("#as2-kind", mask).onchange = (e) => {
      $("#as2-sandbox", mask).style.display = e.target.value === "code" ? "block" : "none";
    };
    $("#as2-save", mask).onclick = async () => {
      const title = $("#as2-title", mask).value.trim();
      if (!title) { toast("请填写作业标题", true); return; }
      const kind = $("#as2-kind", mask).value;
      const sandboxId = $("#as2-sandbox", mask).value;
      if (kind === "code" && !sandboxId) { toast("请选择沙盒任务", true); return; }
      try {
        await api("/api/admin/assignments", { method: "POST", body: {
          title, description: $("#as2-desc", mask).value.trim(),
          due_date: $("#as2-due", mask).value || null,
          points: +$("#as2-points", mask).value || 0,
          kind, sandbox_task_id: sandboxId || null } });
        close();
        toast("已保存到作业库，可继续发布");
        route();
      } catch (e) { toast(e.message, true); }
    };
  };
}

/* ---------- 课程投稿 · 视频（功能键 + 弹窗） ---------- */
async function viewVideoPublish() {
  const d = await api("/api/admin/videos");
  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/upload">← 返回课程库</a>
      <h1 style="margin-top:4px">视频发布</h1>
      <p>发布课程视频，学员可在课程里观看</p></div>
      <div class="row" style="gap:8px"><button class="btn solid" id="vd-open">＋ 发布视频</button></div></div>
    <div class="card" style="padding:14px">
      <div class="between"><b>已发布视频</b><span class="tiny muted">${d.items.length} 个</span></div>
      <div style="margin-top:10px">
        ${d.items.map((v) => `
          <div style="padding:10px 0;border-bottom:1px solid #f2f2f2">
            <div class="between"><b>${esc(v.title)}</b><span class="tiny muted">${esc(v.teacher)}</span></div>
            <a class="tiny" href="${esc(v.url)}" target="_blank">${esc(v.url)}</a>
            ${v.description ? `<div class="small muted" style="margin-top:3px">${esc(v.description)}</div>` : ""}
          </div>`).join("") || '<div class="empty">还没有发布视频</div>'}
      </div>
    </div>`;
  $("#vd-open").onclick = () => {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">发布视频</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <div style="display:flex;flex-direction:column;gap:10px">
          <input class="input" id="vd-title" placeholder="视频标题（必填）">
          <textarea class="textarea" id="vd-desc" rows="3" placeholder="视频简介"></textarea>
          <input class="input" id="vd-url" placeholder="视频链接，或选择下方文件上传">
          <input type="file" id="vd-file" accept="video/*" class="input">
          <button class="btn solid" id="vd-save">发布视频</button>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);
    $("#vd-save", mask).onclick = async () => {
      const title = $("#vd-title", mask).value.trim();
      if (!title) { toast("请填写视频标题", true); return; }
      let url = $("#vd-url", mask).value.trim();
      const f = $("#vd-file", mask).files[0];
      try {
        if (f) {
          const fd = new FormData(); fd.append("file", f);
          const r = await fetch("/api/uploads", { method: "POST", headers: { Authorization: "Bearer " + A.token }, body: fd });
          const j = await r.json();
          if (!r.ok) throw new Error(j.detail || "上传失败");
          url = j.url;
        }
        if (!url) { toast("请上传视频文件或填写链接", true); return; }
        await api("/api/admin/videos", { method: "POST", body: {
          title, description: $("#vd-desc", mask).value.trim(), url } });
        close();
        toast("视频已发布");
        route();
      } catch (e) { toast(e.message, true); }
    };
    $("#vd-title", mask).focus();
  };
}



/* ---------- 任务 / 作业 ---------- */
async function viewTasks() {
  const d = await api("/api/admin/tasks");
  const today = new Date().toISOString().slice(0, 10);
  const rows = d.items.map((t) => `
    <div class="card" style="padding:14px">
      <div class="between"><b>${esc(t.title)}</b>
        <span class="tag ${t.due_date && t.due_date < today ? "red" : "line"}">${t.due_date ? "截止 " + esc(t.due_date) : "无截止日期"}</span></div>
      <div class="tiny muted" style="margin-top:4px">${esc(t.class)} · ${t.points || 0} 积分${t.course ? " · " + esc(t.course) : ""}</div>
      ${t.description ? `<div class="small muted" style="margin-top:6px">${esc(t.description)}</div>` : ""}
      <div class="row" style="gap:8px;margin-top:10px">
        <button class="btn sm solid" data-tsubs="${t.id}">查看提交（${t.submissions || 0}）</button>
      </div>
    </div>`).join("");
  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/classes">← 返回班级管理</a>
      <h1 style="margin-top:4px">任务</h1>
      <p>班级作业与提交情况；在作业库发布新任务</p></div>
      <a class="btn solid" href="#/assignments">＋ 去作业库发布</a></div>
    <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr))">
      ${rows || '<div class="empty">还没有发布任务，去作业库发布</div>'}
    </div>`;
  $$("[data-tsubs]").forEach((b) => b.onclick = () => {
    const t = d.items.find((x) => x.id === +b.dataset.tsubs);
    openSubmissionGrader(+b.dataset.tsubs, t ? t.title : "",
      t ? (t.description || "") : "", t ? (t.kind || "file") : "file");
  });
}

/* ---------- 班级管理 ---------- */
async function viewClasses() {
  const sub = (location.hash.split("/")[2] || "");
  if (sub) return viewClassDetail(+sub);
  const d = await api("/api/admin/classes");
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>班级管理</h1>
      <p>社会学生 / 在校学生分开管理；点进班级看学员进度、发作业提醒</p></div>
      <div class="row" style="gap:8px"><a class="btn" href="#/tasks">任务</a><a class="btn" href="#/assignments">作业库</a></div></div>
    <div class="grid" style="grid-template-columns:1fr 380px;align-items:start">
      <div>
        <div class="grid" style="grid-template-columns:1fr 1fr">
          ${d.items.map((c) => `
            <a class="card" href="#/classes/${c.id}" style="display:block;color:inherit">
              <div class="between"><b>${esc(c.name)}</b>
                <span class="tag ${c.kind === "social" ? "green" : "line"}">${esc(c.kind_label)}</span></div>
              <div class="tiny muted" style="margin-top:6px">${c.members} 名学员</div>
              <div class="tiny muted">${esc(c.course || "未绑定课程")}</div>
            </a>`).join("") || '<div class="empty">还没有班级，先创建一个</div>'}
        </div>
      </div>
      <div class="card" style="padding:14px">
        <b>新建班级</b>
        <p class="small muted" style="margin:6px 0 10px">建班和发布课程合并：去课程投稿，填写班级名称和面向学生类型，发布后自动创建班级</p>
        <button class="btn solid" id="cl-open" style="width:100%">＋ 新建班级</button>
      </div>
    </div>`;
  $("#cl-open").onclick = () => { location.hash = "#/upload/new"; };
}

async function viewClassDetail(cid) {
  const [d, subs] = await Promise.all([
    api("/api/admin/classes/" + cid),
    api(`/api/admin/classes/${cid}/submissions`),
  ]);
  const c = d.class;
  const avg = d.members.length
    ? Math.round(d.members.reduce((n, m) => n + m.progress, 0) / d.members.length) : 0;
  const submitModal = async (tid, title) => {
    try {
      const r = await api(`/api/admin/tasks/${tid}/submissions`);
      const mask = document.createElement("div");
      mask.className = "modal-mask";
      mask.innerHTML = `
        <div class="modal wide">
          <div class="between" style="margin-bottom:10px">
            <b style="font-size:17px">${esc(title)} · 提交 ${r.items.length} 份</b>
            <button class="btn sm ghost" data-close>关闭</button>
          </div>
          ${r.items.map((x) => `<div style="padding:9px 0;border-bottom:1px solid #f2f2f2">
            <div class="between"><b class="small">${esc(x.student)}</b><span class="tiny muted">${esc(x.created_at)}</span></div>
            ${x.content ? `<div class="small" style="margin-top:3px">${esc(x.content)}</div>` : ""}
            ${x.code ? `<pre class="tiny" style="margin-top:4px;background:#111;color:#0f0;padding:8px;border-radius:6px;max-height:140px;overflow:auto">${esc(x.code)}</pre>` : ""}
            ${x.attachment_url ? `<a class="tiny" href="${esc(x.attachment_url)}" target="_blank" download="${esc(x.attachment_name || '')}">📎 ${esc(x.attachment_name || "附件")}（下载）</a>` : ""}
          </div>`).join("") || '<div class="empty">还没有学生提交</div>'}
        </div>`;
      document.body.appendChild(mask);
      const close = () => mask.remove();
      mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
      mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    } catch (e) { toast(e.message, true); }
  };
  const openNotice = () => {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">发布课堂通知</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <div style="display:flex;flex-direction:column;gap:10px">
          <input class="input" id="cn-title" placeholder="通知标题">
          <textarea class="textarea" id="cn-content" rows="5" placeholder="通知内容，学员在课堂页-通知公告查看"></textarea>
          <button class="btn solid" id="cn-save">发布通知</button>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    $("#cn-save", mask).onclick = async () => {
      const title = $("#cn-title", mask).value.trim();
      const content = $("#cn-content", mask).value.trim();
      if (!title || !content) { toast("请填写标题和内容", true); return; }
      try {
        await api(`/api/admin/courses/${c.course_id}/announcements`, { method: "POST", body: { title, content } });
        close(); toast("通知已发布"); route();
      } catch (e) { toast(e.message, true); }
    };
  };
  const openCheckin = () => {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">发起签到</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <p class="small muted" style="margin:0 0 8px">今日 ${esc(d.checkin.day)}，已有 ${d.checkin.count}/${d.checkin.total} 人签到。</p>
        <p class="small muted" style="margin:0 0 12px">发起后会在课堂通知里提醒学生去「在线签到」。</p>
        <button class="btn solid" id="ck-open">发起签到</button>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    $("#ck-open", mask).onclick = async () => {
      try {
        await api(`/api/admin/classes/${cid}/checkin-open`, { method: "POST" });
        close(); toast("已发起签到，学生在课堂通知里可见"); route();
      } catch (e) { toast(e.message, true); }
    };
  };
  const openInsight = async () => {
    try {
      const r = await api(`/api/admin/ai/class/${cid}`);
      const mask = document.createElement("div");
      mask.className = "modal-mask";
      mask.innerHTML = `
        <div class="modal wide">
          <div class="between" style="margin-bottom:10px">
            <b style="font-size:17px">AI 学情分析</b>
            <button class="btn sm ghost" data-close>关闭</button>
          </div>
          <div class="card tight" style="background:#fff8f8;border-color:#f0c2c2">
            <div class="small" style="line-height:1.8">${esc(r.summary)}</div>
            <div class="row" style="gap:8px;margin-top:8px;flex-wrap:wrap">
              <span class="tag red">学员 ${r.stats.members}</span>
              <span class="tag line">平均进度 ${r.stats.avg}%</span>
              <span class="tag line">作业 ${r.stats.tasks}</span>
              <span class="tag line">提交率 ${r.stats.submit_rate}%</span>
            </div>
          </div>
          <b style="display:block;margin:14px 0 6px">建议动作</b>
          <ul class="small" style="margin:0;padding-left:18px;line-height:1.9">
            ${r.suggestions.map((x) => `<li>${esc(x)}</li>`).join("")}
          </ul>
          ${r.risks.length ? `<b style="display:block;margin:14px 0 6px">需要关注</b>
            <div class="row" style="gap:6px;flex-wrap:wrap">
              ${r.risks.map((x) => `<span class="tag red">${esc(x.name)} ${x.progress}%</span>`).join("")}
            </div>` : ""}
        </div>`;
      document.body.appendChild(mask);
      const close = () => mask.remove();
      mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
      mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    } catch (e) { toast(e.message, true); }
  };
  const openPublish = () => {
    const mask = document.createElement("div");
    mask.className = "modal-mask";
    mask.innerHTML = `
      <div class="modal">
        <div class="between" style="margin-bottom:10px">
          <b style="font-size:17px">发布</b>
          <button class="btn sm ghost" data-close>关闭</button>
        </div>
        <div style="display:flex;flex-direction:column;gap:8px">
          <button class="btn solid" id="pb-notice">发布课堂通知</button>
          <a class="btn" href="#/assignments?class=${cid}">发布作业</a>
          <button class="btn" id="pb-checkin">发起签到</button>
        </div>
      </div>`;
    document.body.appendChild(mask);
    const close = () => mask.remove();
    mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
    mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);
    $("#pb-notice", mask).onclick = () => { close(); openNotice(); };
    $("#pb-checkin", mask).onclick = () => { close(); openCheckin(); };
  };
  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/classes">← 返回班级列表</a>
      <h1 style="margin-top:4px">${esc(c.name)}</h1>
      <p><span class="tag ${c.kind === "social" ? "green" : "line"}">${esc(c.kind_label)}</span>
        ${esc(c.course || "未绑定课程")} · ${d.members.length} 名学员</p>
      ${c.course_id ? "" : `<div class="row" style="gap:8px;margin-top:6px">
        <select class="select" id="cls-bind" style="max-width:280px"><option value="">选择要绑定的课程</option></select>
        <button class="btn sm" id="cls-bind-go">绑定课程</button></div>`}</div>
      <div class="row" style="gap:8px;flex-wrap:wrap">
        ${c.course_id ? `<a class="btn" href="#/upload/view/${c.course_id}">课程详情</a>
          <a class="btn" href="#/upload/classroom/${c.course_id}">进入课堂</a>` : ""}
        <button class="btn solid" id="cls-publish">＋ 发布</button>
      </div></div>
    <div class="grid g4" style="margin-bottom:14px">
      <button class="card tight" id="stat-members" style="text-align:left;cursor:pointer">
        <div class="tiny muted">学员数</div><b style="font-size:22px">${d.members.length}</b></button>
      <button class="card tight" id="stat-progress" style="text-align:left;cursor:pointer">
        <div class="tiny muted">平均进度</div><b style="font-size:22px">${avg}%</b></button>
      <a class="card tight" href="#/tasks" style="color:inherit">
        <div class="tiny muted">作业任务</div><b style="font-size:22px">${d.tasks.length}</b></a>
      <a class="card tight" href="#/checkin/${cid}" style="color:inherit">
        <div class="tiny muted">今日签到</div><b style="font-size:22px">${d.checkin.count}/${d.checkin.total}</b></a>
    </div>
    <div class="grid" style="grid-template-columns:1fr 380px;align-items:start">
      <div>
        <div class="card" id="members-card" style="padding:14px">
          <b>学员进度</b>
          <div style="margin-top:10px">
            ${d.members.map((m) => `
              <div style="padding:9px 0;border-bottom:1px solid #f2f2f2">
                <div class="between"><b class="small">${esc(m.name)}</b>
                  <span class="tiny muted">${m.progress}%</span></div>
                <div class="tiny muted">${esc(m.school)}${m.major ? " · " + esc(m.major) : ""}</div>
                <div class="mini-bar" style="margin-top:5px"><i style="width:${m.progress}%"></i></div>
              </div>`).join("") || '<div class="empty">班级还没有学员</div>'}
          </div>
        </div>
        <div class="card" style="padding:14px;margin-top:12px">
          <div class="between"><b>作业管理与提醒</b>
            <span class="row" style="gap:10px">
              <a class="small" href="#/assignments?class=${cid}">＋ 发布作业</a>
              <a class="small" href="#/tasks">全部任务 →</a>
            </span></div>
          <div style="margin-top:8px">
            ${d.tasks.map((t) => `
              <div style="padding:9px 0;border-bottom:1px solid #f2f2f2">
                <div class="between"><div><b class="small">${esc(t.title)}</b>
                  <span class="tag line" style="margin-left:6px">已提醒本班</span></div>
                  <button class="btn sm solid" data-ctask="${t.id}" data-ctask-title="${esc(t.title)}">查看提交（${t.submissions || 0}）</button></div>
                ${t.description ? `<div class="small muted" style="margin-top:3px">${esc(t.description)}</div>` : ""}
                <div class="tiny muted" style="margin-top:2px">${t.due_date ? "截止 " + esc(t.due_date) : "无截止日期"} · ${t.points || 0} 积分</div>
              </div>`).join("") || '<div class="empty">还没有作业，点「发布作业」创建</div>'}
          </div>
        </div>
      </div>
      <div>
        <div class="card" style="padding:14px">
          <div class="between"><b>今日签到</b>
            <a class="small" href="#/checkin/${cid}">查看详情 · ${d.checkin.count}/${d.checkin.total} 人</a></div>
          <div class="tiny muted" style="margin-top:4px">${esc(d.checkin.day)}</div>
          <div style="margin-top:8px">
            ${d.checkin.checked.map((x) => `<div class="between" style="padding:5px 0">
              <span class="small">${esc(x.name)}</span><span class="tiny muted">${esc(x.time)}</span></div>`).join("") || '<div class="empty">今天还没有人签到</div>'}
          </div>
        </div>
        <div class="card" style="padding:14px;margin-top:12px">
          <div class="between"><b>最近提交</b>
            <span class="row" style="gap:8px"><span class="tiny muted">${subs.items.length} 份</span>
              <a class="small" href="#/tasks">全部作业 →</a></span></div>
          <div style="margin-top:8px">
            ${subs.items.slice(0, 5).map((x) => `<div style="padding:7px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><b class="small">${esc(x.student)}</b><span class="tiny muted">${esc(x.created_at)}</span></div>
              <div class="tiny muted">${esc(x.task)}</div>
            </div>`).join("") || '<div class="empty">还没有学生提交</div>'}
          </div>
        </div>
      </div>
    </div>`;
  $$("[data-ctask]").forEach((b) => b.onclick = () => {
    const t = (d.tasks || []).find((x) => x.id === +b.dataset.ctask);
    openSubmissionGrader(+b.dataset.ctask, b.dataset.ctaskTitle,
      t ? (t.description || "") : "", t ? (t.kind || "file") : "file");
  });
  const bindGo = $("#cls-bind-go");
  if (bindGo) {
    const sel = $("#cls-bind");
    api("/api/admin/courses").then((cd) => {
      sel.innerHTML = '<option value="">选择要绑定的课程</option>' +
        cd.items.map((x) => `<option value="${x.id}">${esc(x.title)}</option>`).join("");
    }).catch(() => {});
    bindGo.onclick = async () => {
      if (!sel.value) { toast("请选择课程", true); return; }
      try {
        await api(`/api/admin/classes/${cid}`, { method: "PATCH", body: { course_id: +sel.value } });
        toast("已绑定课程"); route();
      } catch (e) { toast(e.message, true); }
    };
  }
  (() => {
    const fab = document.createElement("button");
    fab.className = "ai-fab";
    fab.id = "ai-fab";
    fab.title = "AI 班级分析";
    fab.innerHTML = "AI<span>●</span>";
    document.body.appendChild(fab);
    let panel = null;
    let loading = false;
    fab.onclick = async () => {
      if (panel) { panel.classList.toggle("open"); return; }
      if (loading) return;
      loading = true;
      fab.innerHTML = "…";
      try {
        const r = await api(`/api/admin/ai/class/${cid}`);
        const taskAttention = (d.tasks || []).filter((t) => !t.submissions);
        panel = document.createElement("div");
        panel.className = "ai-panel open";
        panel.id = "ai-panel";
        panel.innerHTML = `
          <div class="between" style="margin-bottom:8px">
            <b>AI 班级分析</b><button class="btn sm ghost" id="ai-close">收起</button>
          </div>
          <div class="ai-block">
            <div class="small" style="line-height:1.8">${esc(r.summary)}</div>
          </div>
          <div class="ai-block">
            <b class="small">上课进度提示</b>
            <div class="small muted" style="margin-top:4px;line-height:1.7">${esc(r.progress_hint || "")}</div>
          </div>
          <div class="ai-block">
            <b class="small">建议动作</b>
            <ul class="small" style="margin:4px 0 0;padding-left:16px;line-height:1.8">
              ${r.suggestions.map((x) => `<li>${esc(x)}</li>`).join("")}
            </ul>
          </div>
          <div class="ai-block">
            <b class="small">需要关注</b>
            <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:4px">
              ${r.risks.length ? r.risks.map((x) => `<span class="tag red">${esc(x.name)} ${x.progress}%</span>`).join("") : '<span class="tiny muted">暂无进度落后学员</span>'}
            </div>
            ${taskAttention.length ? `<div class="tiny muted" style="margin-top:6px">零提交作业：${taskAttention.map((t) => esc(t.title)).join("、")}</div>` : ""}
          </div>`;
        document.body.appendChild(panel);
        $("#ai-close", panel).onclick = () => panel.classList.remove("open");
      } catch (e) { toast(e.message, true); }
      loading = false;
      fab.innerHTML = "AI<span>●</span>";
    };
  })();
  const pb = $("#cls-publish");
  if (pb) pb.onclick = openPublish;
  const scrollMembers = () => { const el = document.getElementById("members-card"); if (el) el.scrollIntoView({ behavior: "smooth" }); };
  const sm = $("#stat-members"); if (sm) sm.onclick = scrollMembers;
  const sp = $("#stat-progress"); if (sp) sp.onclick = scrollMembers;
}

function aiSplitModal(SB, redraw, editor) {
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:18px">AI 课程拆解</b>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <p class="small muted" style="margin:0 0 10px">按课程主题生成章节与课时结构（规则生成，用于演示），生成后可一键应用到草稿。</p>
      <div class="grid" style="grid-template-columns:1fr 1fr;gap:8px">
        <input class="input" id="as-title" placeholder="课程主题" value="${esc($("#sb-title").value)}">
        <input class="input" id="as-summary" placeholder="课程目标 / 简介" value="${esc($("#sb-summary").value)}">
        <div class="row" style="gap:8px">
          <input class="input" id="as-hours" type="number" min="4" max="120" value="${+$("#sb-hours").value || 20}">
          <select class="select" id="as-level">${["入门", "进阶", "实战"].map((x) => `<option ${x === $("#sb-level").value ? "selected" : ""}>${x}</option>`).join("")}</select>
          <select class="select" id="as-domain">${["系统", "数据库", "迁移", "AI", "硬件"].map((x) => `<option ${x === $("#sb-domain").value ? "selected" : ""}>${x}</option>`).join("")}</select>
        </div>
        <button class="btn solid" id="as-go" style="align-self:end">生成拆解</button>
      </div>
      <div id="as-result" style="margin-top:12px"></div>
      <div class="row" style="gap:8px;margin-top:12px;justify-content:flex-end">
        <button class="btn" data-close>取消</button>
        <button class="btn solid" id="as-apply" disabled>应用到草稿</button>
      </div>
    </div>`;
  document.body.appendChild(mask);
  let generated = null;
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  mask.querySelectorAll("[data-close]").forEach((b) => b.onclick = close);

  $("#as-go").onclick = async () => {
    const title = $("#as-title").value.trim();
    if (title.length < 2) { toast("请填写课程主题", true); return; }
    const btn = $("#as-go");
    btn.disabled = true;
    btn.textContent = "生成中…";
    try {
      const d = await api("/api/admin/courses/ai-split", { method: "POST", body: {
        title, summary: $("#as-summary").value.trim(),
        hours: +$("#as-hours").value || 20,
        level: $("#as-level").value, domain: $("#as-domain").value } });
      generated = d;
      $("#as-result").innerHTML = `
        <div class="tiny muted" style="margin-bottom:8px">${esc(d.note)}</div>
        ${d.chapters.map((ch, i) => `
          <div class="card tight" style="margin-bottom:8px">
            <div class="between"><b>第 ${i + 1} 章 · ${esc(ch.title)}</b>
              <span class="tiny muted">${ch.lessons.length} 节</span></div>
            <div style="margin-top:4px">
              ${ch.lessons.map((l) => `<div class="small" style="padding:4px 0;border-bottom:1px solid #f5f5f5">
                <span class="tag line">${l.kind === "lab" ? "实验" : l.kind === "doc" ? "文档" : "视频"}</span>
                ${esc(l.title)} <span class="tiny muted">· ${l.duration_min} 分钟</span></div>`).join("")}
            </div>
          </div>`).join("")}`;
      $("#as-apply").disabled = false;
    } catch (e) { toast(e.message, true); }
    btn.disabled = false;
    btn.textContent = "重新生成";
  };
  $("#as-apply").onclick = () => {
    if (!generated) return;
    SB.chapters = generated.chapters.map((ch) => ({ title: ch.title, lessons: ch.lessons.map((l) => ({ ...l })) }));
    SB.sel = { ci: 0, li: SB.chapters[0].lessons.length ? 0 : -1 };
    redraw(); editor();
    close();
    toast("已应用 AI 拆解结构，可继续编辑后发布");
  };
}

/* ---------- 教师端：课程查看与课堂 ---------- */
async function viewCourseAdminView(cid) {
  const c = await api(`/api/admin/courses/${cid}`);
  const total = c.chapters.reduce((n, ch) => n + ch.lessons.length, 0);
  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/upload">← 返回课程库</a>
      <h1 style="margin-top:4px">${esc(c.title)}</h1>
      <p>${esc(c.code)} · ${esc(c.domain)} · ${esc(c.kind)} · ${esc(c.level)} · ${c.hours} 学时 · ${total} 课时</p></div>
      <div class="row" style="gap:8px">
        <a class="btn" href="#/upload/classroom/${cid}">进入课堂</a>
        <a class="btn solid" href="#/upload/edit/${cid}">编辑课程内容</a>
      </div></div>
    <div class="grid" style="grid-template-columns:1fr 320px;align-items:start">
      <div>
        ${c.chapters.map((ch, i) => `
          <div class="card" style="padding:14px;margin-bottom:12px">
            <div class="between"><b>第 ${i + 1} 章 · ${esc(ch.title)}</b><span class="tiny muted">${ch.lessons.length} 节</span></div>
            <div style="margin-top:8px">
              ${ch.lessons.map((l) => `
                <div class="between" style="padding:7px 0;border-bottom:1px solid #f2f2f2">
                  <span class="small">${esc(l.title)} <span class="tiny muted">· ${l.duration_min} 分钟</span></span>
                  <span class="row" style="gap:6px">
                    <span class="tag line">${l.kind === "doc" ? "文档" : l.kind === "lab" ? "实验" : l.kind === "quiz" ? "测验" : "视频"}</span>
                    ${l.video_url ? `<a class="tiny" href="${esc(l.video_url)}" target="_blank">视频</a>` : ""}
                    ${l.attachment_url ? `<a class="tiny" href="${esc(l.attachment_url)}" target="_blank" download="${esc(l.attachment_name || '')}">文档（下载）</a>` : ""}
                  </span>
                </div>`).join("") || '<div class="small muted">还没有课时</div>'}
            </div>
          </div>`).join("")}
      </div>
      <div class="card" style="padding:14px">
        <b>课程信息</b>
        <p class="small muted" style="margin:8px 0 0;white-space:pre-wrap">${esc(c.summary || "暂无简介")}</p>
      </div>
    </div>`;
}

async function viewClassroomAdmin(cid) {
  const [c, d] = await Promise.all([
    api(`/api/admin/courses/${cid}`),
    api(`/api/courses/${cid}/classroom`),
  ]);
  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/upload/view/${cid}">← 返回课程</a>
      <h1 style="margin-top:4px">课堂 · ${esc(c.title)}</h1>
      <p>通知公告、课时与签到（教师视角）</p></div>
      <span class="tag red">今日签到 ${d.checkin.count_today} 人</span></div>
    <div class="grid" style="grid-template-columns:1fr 320px;align-items:start">
      <div class="card" style="padding:14px">
        <b>通知公告</b>
        <div style="margin-top:8px">
          ${d.announcements.map((a) => `<div style="padding:9px 0;border-bottom:1px solid #f2f2f2">
            <div class="between"><b class="small">${esc(a.title)}</b><span class="tiny muted">${esc(a.created_at)}</span></div>
            <div class="small muted" style="margin-top:3px;white-space:pre-wrap">${esc(a.content)}</div>
          </div>`).join("") || '<div class="empty">还没有通知</div>'}
        </div>
      </div>
      <div>
        <div class="card" style="padding:14px">
          <div class="between"><b>课时</b><span class="tiny muted">${d.lessons.length} 节</span></div>
          <div style="margin-top:6px">
            ${d.lessons.map((l) => `<div class="small" style="padding:5px 0;border-bottom:1px solid #f5f5f5">${esc(l.title)}</div>`).join("")}
          </div>
        </div>
        <div class="card" style="padding:14px;margin-top:12px">
          <b>今日签到</b>
          <div class="tiny muted" style="margin-top:4px">${esc(d.checkin.day)} · ${d.checkin.count_today} 人</div>
          <div class="tiny muted" style="margin-top:8px">学员签到状态在班级详情「今日签到」查看。</div>
        </div>
      </div>
    </div>`;
}

/* ---------- 签到详情 ---------- */
async function viewCheckinAdmin() {
  const cid = +(location.hash.replace(/^#\/?/, "").split("/")[1] || 0);
  const d = await api(`/api/admin/classes/${cid}/checkin`);
  const modeLabel = { click: "点击签到", qrcode: "二维码签到", location: "位置签到" };
  const latest = d.sessions[0];
  $("#main").innerHTML = `
    <div class="page-head"><div>
      <a class="small" href="#/classes/${cid}">← 返回班级</a>
      <h1 style="margin-top:4px">签到 · ${esc(d.class.name)}</h1>
      <p>${esc(d.day)} · 已签到 ${d.signed.length} 人 / 未签到 ${d.unsigned.length} 人</p></div>
      <span class="tag ${d.unsigned.length ? "red" : "green"}">${d.unsigned.length ? "未签到 " + d.unsigned.length + " 人" : "全部已签到"}</span></div>
    <div class="grid" style="grid-template-columns:1fr 360px;align-items:start">
      <div class="grid g2">
        <div class="card" style="padding:14px">
          <b>已签到（${d.signed.length}）</b>
          <div style="margin-top:8px">
            ${d.signed.map((x) => `<div class="between" style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <span class="small">${esc(x.name)}</span><span class="tiny muted">${esc(x.time)}</span></div>`).join("") || '<div class="empty">还没有人签到</div>'}
          </div>
        </div>
        <div class="card" style="padding:14px">
          <b>未签到（${d.unsigned.length}）</b>
          <div style="margin-top:8px">
            ${d.unsigned.map((x) => `<div style="padding:6px 0;border-bottom:1px solid #f2f2f2">
              <span class="small">${esc(x.name)}</span></div>`).join("") || '<div class="empty">全部已签到</div>'}
          </div>
        </div>
      </div>
      <div>
        <div class="card" style="padding:14px">
          <b>发起签到</b>
          <div style="display:flex;flex-direction:column;gap:8px;margin-top:10px">
            <select class="select" id="ck-mode">
              <option value="click">点击签到</option>
              <option value="qrcode">二维码签到</option>
              <option value="location">位置签到</option>
            </select>
            <select class="select" id="ck-dur">
              <option value="15">限时 15 分钟</option>
              <option value="30" selected>限时 30 分钟</option>
              <option value="60">限时 60 分钟</option>
            </select>
            <input class="input" id="ck-loc" placeholder="签到地点（位置签到时填写）" style="display:none">
            <button class="btn solid" id="ck-open">发起签到</button>
          </div>
        </div>
        <div class="card" style="padding:14px;margin-top:12px">
          <b>最近签到活动</b>
          <div style="margin-top:8px">
            ${d.sessions.map((s) => `<div style="padding:7px 0;border-bottom:1px solid #f2f2f2">
              <div class="between"><span class="small">${modeLabel[s.mode] || s.mode}</span>
                <span class="tag ${s.active ? "green" : "line"}">${s.active ? "进行中" : "已结束"}</span></div>
              <div class="tiny muted">${s.open_at}–${s.close_at}${s.code ? " · 签到码 " + esc(s.code) : ""}${s.location ? " · " + esc(s.location) : ""}${s.active ? " · 剩余 " + s.remaining + " 分钟" : ""}</div>
            </div>`).join("") || '<div class="empty">还没有发起过签到</div>'}
          </div>
        </div>
      </div>
    </div>`;
  $("#ck-mode").onchange = (e) => {
    $("#ck-loc").style.display = e.target.value === "location" ? "block" : "none";
  };
  $("#ck-open").onclick = async () => {
    try {
      const s = await api(`/api/admin/classes/${cid}/checkin-sessions`, { method: "POST", body: {
        mode: $("#ck-mode").value, duration_min: +$("#ck-dur").value,
        location: $("#ck-loc").value.trim() } });
      toast(s.mode === "qrcode" ? "已发起二维码签到，签到码 " + s.code : "签到已发起");
      route();
    } catch (e) { toast(e.message, true); }
  };
}

/* ---------- 作业提交与批改 ---------- */
async function openSubmissionGrader(tid, title, desc, kind) {
  const r = await api(`/api/admin/tasks/${tid}/submissions`);
  const mask = document.createElement("div");
  mask.className = "modal-mask";
  mask.innerHTML = `
    <div class="modal wide">
      <div class="between" style="margin-bottom:10px">
        <b style="font-size:17px">${esc(title)} · 提交 ${r.items.length} 份</b>
        <button class="btn sm ghost" data-close>关闭</button>
      </div>
      <div class="card tight" style="margin-bottom:12px;background:#fafafa">
        <div class="row" style="gap:8px;align-items:center">
          <span class="tag ${kind === "code" ? "red" : "line"}">${kind === "code" ? "编程作业" : "文件作业"}</span>
          <b class="small">作业要求</b></div>
        <div class="small" style="margin-top:6px;white-space:pre-wrap;line-height:1.7">${esc(desc || "老师没有填写额外要求")}</div>
      </div>
      ${r.items.map((x) => `
        <div style="padding:10px 0;border-bottom:1px solid #f2f2f2" data-row="${x.id}">
          <div class="between">
            <b class="small">${esc(x.student)}</b>
            <span class="row" style="gap:8px">
              <span class="tiny muted">${esc(x.created_at)}</span>
              <span class="tag ${x.score == null ? "line" : x.score >= 60 ? "green" : "red"}" data-score-tag="${x.id}">${x.score == null ? "未批改" : x.score + " 分"}</span>
              <button class="btn sm" data-ai="${x.id}">AI 批改建议</button>
            </span>
          </div>
          ${x.content ? `<div class="small" style="margin-top:4px">${esc(x.content)}</div>` : ""}
          ${x.code ? `<pre class="tiny" style="margin-top:6px;background:#111;color:#0f0;padding:10px;border-radius:6px;max-height:180px;overflow:auto">${esc(x.code)}</pre>` : ""}
          ${x.attachment_url ? `<div style="margin-top:4px"><a class="tiny" href="${esc(x.attachment_url)}" target="_blank" download="${esc(x.attachment_name || '')}">📎 ${esc(x.attachment_name || "附件")}（下载）</a></div>` : ""}
          <div class="row" style="gap:8px;margin-top:8px;align-items:flex-start">
            <input class="input" type="number" min="0" max="100" style="width:90px" id="gs-${x.id}" value="${x.score == null ? "" : x.score}" placeholder="分数">
            <textarea class="textarea" rows="2" id="gc-${x.id}" placeholder="评语" style="flex:1">${esc(x.comment || "")}</textarea>
            <button class="btn sm solid" data-save="${x.id}">保存评分</button>
          </div>
          <div class="tiny muted" style="margin-top:4px" data-air="${x.id}"></div>
        </div>`).join("") || '<div class="empty">还没有学生提交</div>'}
    </div>`;
  document.body.appendChild(mask);
  const close = () => mask.remove();
  mask.addEventListener("click", (e) => { if (e.target === mask) close(); });
  mask.querySelectorAll("[data-close]").forEach((x) => x.onclick = close);

  mask.querySelectorAll("[data-ai]").forEach((b) => b.onclick = async () => {
    const sid = +b.dataset.ai;
    const item = r.items.find((x) => x.id === sid);
    const out = mask.querySelector(`[data-air="${sid}"]`);
    if (out) out.textContent = "AI 分析中…";
    try {
      const g = await api("/api/admin/ai/review", { method: "POST", body: {
        task_title: title, content: item.content || "",
        attachment_name: item.attachment_name || "",
        code: item.code || "", language: item.language || "", kind } });
      const sc = mask.querySelector(`#gs-${sid}`);
      const cm = mask.querySelector(`#gc-${sid}`);
      if (sc) sc.value = g.score;
      if (cm) cm.value = `${g.grade}：${g.comments.join(" ")} ${g.next_step}`;
      if (out) out.textContent = `AI 建议 ${g.score} 分（${g.grade}），可修改后保存`;
    } catch (e) { if (out) out.textContent = e.message; }
  });

  mask.querySelectorAll("[data-save]").forEach((b) => b.onclick = async () => {
    const sid = +b.dataset.save;
    const score = +(mask.querySelector(`#gs-${sid}`).value || 0);
    const comment = mask.querySelector(`#gc-${sid}`).value.trim();
    try {
      await api(`/api/admin/submissions/${sid}/grade`, { method: "PATCH", body: { score, comment } });
      const tag = mask.querySelector(`[data-score-tag="${sid}"]`);
      if (tag) {
        tag.textContent = score + " 分";
        tag.className = "tag " + (score >= 60 ? "green" : "red");
      }
      toast("评分已保存");
    } catch (e) { toast(e.message, true); }
  });
}
