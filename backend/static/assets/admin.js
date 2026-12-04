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
  mapping: ["能力映射", "◎"],
  resources: ["学习资源", "▥"],
  certs: ["证书审核", "✓"],
  projects: ["项目审核", "▣"],
  students: ["学员看板", "▤"],
  apps: ["投递管理", "◇"],
};

function layout() {
  const role = A.user.role;
  const items = role === "teacher" ? ["overview", "mapping", "certs", "projects", "resources", "students"]
    : ["overview", "students", "certs", "projects", "resources", "apps"];
  $("#admin").innerHTML = `
  <div class="shell">
    <aside class="rail">
      <div class="brand"><span class="mark">K</span>
        <div><b>教学端</b><span>鲲鹏创新人才</span></div></div>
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
    A.token = ""; localStorage.removeItem("kp_token"); gate();
  };
  route();
}

function route() {
  const head = (location.hash.replace(/^#\/?/, "") || "overview").split("/")[0];
  A.route = head;
  $$(".rail a[data-nav]").forEach((a) => a.classList.toggle("on", a.dataset.nav === head));
  const fn = { overview: viewOverview, mapping: viewMapping, resources: viewResourcesAdmin,
               certs: viewCertsAdmin, projects: viewProjectReviews,
               students: viewStudents, apps: viewApps }[head] || viewOverview;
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
  const d = await api("/api/admin/overview");
  const k = d.kpi;
  $("#main").innerHTML = `
    <div class="page-head"><div><h1>教学概览</h1>
      <p>证据驱动的口径：所有数据都能追溯到具体学员与课程</p></div></div>
    <div class="stats" style="margin-top:0">
      <div class="stat"><b>${k.students}</b><span>学员</span></div>
      <div class="stat"><b>${k.courses}</b><span>课程</span></div>
      <div class="stat"><b>${k.evidences}</b><span>能力证据</span></div>
      <div class="stat"><b>${k.badges}</b><span>已发徽章</span></div>
    </div>
    <div class="grid g2" style="margin-top:18px;align-items:start">
      <div class="card">
        <div class="between"><b>各方向平均证据分</b><span class="tiny muted">按能力项证据权重均值</span></div>
        <div style="margin-top:12px">
          ${d.domain_avg.map((x) => `
            <div class="row" style="margin-bottom:10px">
              <span class="small" style="width:70px">${esc(x.domain)}</span>
              <div class="bar grow"><i style="width:${Math.min(100, x.avg)}%"></i></div>
              <span class="small mono" style="width:40px;text-align:right">${x.avg}</span>
            </div>`).join("") || '<div class="small muted">暂无证据</div>'}
        </div>
      </div>
      <div class="card">
        <div class="between"><b>证据最多的能力项</b><span class="tiny muted">TOP 5</span></div>
        <div style="margin-top:10px">
          ${d.top_competencies.map((c, i) => `
            <div class="between" style="padding:7px 0;border-bottom:1px dashed var(--line)">
              <span class="small">${i + 1}. <span class="mono tiny muted">${esc(c.code)}</span> ${esc(c.title)}</span>
              <span class="tag brand">${c.score}</span>
            </div>`).join("") || '<div class="small muted">暂无</div>'}
        </div>
      </div>
    </div>
    <div class="grid g3" style="margin-top:18px">
      <div class="card tight"><div class="small muted">在招岗位</div><b style="font-size:22px">${k.jobs}</b></div>
      <div class="card tight"><div class="small muted">投递总数</div><b style="font-size:22px">${k.applications}</b></div>
      <div class="card tight"><div class="small muted">学员平均能力分</div>
        <b style="font-size:22px">${d.domain_avg.length ? Math.round(d.domain_avg.reduce((s, x) => s + x.avg, 0) / d.domain_avg.length) : 0}</b></div>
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
      <p>投递时记录了匹配快照（满足几项 / 要求几项），便于复盘</p></div></div>
    <div class="card">
      <table style="width:100%;border-collapse:collapse;font-size:13.5px">
        <thead><tr>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">候选人</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">岗位</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">匹配快照</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">时间</th>
          <th style="text-align:left;padding:8px 10px;color:var(--muted);font-size:12px">状态</th>
        </tr></thead>
        <tbody>
        ${d.items.map((a) => `
          <tr style="border-top:1px solid var(--line)">
            <td style="padding:10px"><b>${esc(a.candidate)}</b><div class="tiny muted">${esc(a.school || "")}</div></td>
            <td style="padding:10px" class="small">${esc(a.job)}</td>
            <td style="padding:10px"><span class="tag brand">${esc(a.match_snapshot || "-")}</span></td>
            <td style="padding:10px" class="small muted">${esc(a.created_at)}</td>
            <td style="padding:10px">
              <select class="select" data-app="${a.id}" style="padding:5px 8px;font-size:12.5px;width:110px">
                ${flow.map((s) => `<option ${s === a.status ? "selected" : ""}>${s}</option>`).join("")}
              </select>
            </td>
          </tr>`).join("") || '<tr><td colspan="5"><div class="empty">暂无投递</div></td></tr>'}
        </tbody>
      </table>
    </div>`;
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
  if (!location.hash) location.hash = "#/overview";
  if (!A.token) return gate();
  try {
    const me = await api("/api/auth/me");
    if (me.role === "student") return gate(false, "该账号是学生账号，请从学习端登录");
    A.user = me; layout();
  } catch (e) {
    gate(e.status === 401, e.status === 401 ? "" : (e.message || ""));
  }
})();
