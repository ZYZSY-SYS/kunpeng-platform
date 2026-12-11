import pathlib

p = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2\backend\static\assets\app.js")
s = p.read_text(encoding="utf-8")

# 卡片加“加入课程 / 继续学习”
s = s.replace('''          <div class="foot"><span>${c.lesson_count} 节 · ${c.hours} 课时</span>
            <span>${c.progress != null ? "已学 " + c.progress + "%" : esc(c.domain)}</span></div>
        </div>
      </article>`).join("");''','''          <div class="foot"><span>${c.lesson_count} 节 · ${c.hours} 课时</span>
            <span>${c.progress != null ? "已学 " + c.progress + "%" : esc(c.domain)}</span></div>
          <div class="row" style="margin-top:8px">
            ${!S.user ? '<button class="btn sm" data-login>登录后加入</button>'
              : c.enrolled ? '<button class="btn sm solid" data-go-course="' + c.id + '">继续学习</button>'
                : `<button class="btn sm solid" data-enroll="${c.id}">加入课程</button>`}
          </div>
        </div>
      </article>`).join("");''', 1)

# 头部：搜索 + 我的课程；统计过滤
s = s.replace('''  layout("courses", `
    <div class="section-head" style="margin-top:0"><div><h2>课程资源</h2>
      <p>共 ${d.items.length} 门课程，完成整门课即生成对应的能力证据</p>''','''  const items = S.courseMine ? d.items.filter((c) => c.enrolled) : d.items;
  const cards = items.map((c) => `''', 1)
# 上面会与原有 cards 定义冲突；改为直接去掉原 cards 行
s = s.replace('''  const cards = items.map((c) => `
    <article class="course" data-course="${c.id}">
      <div class="top"''','''  const cards = items.map((c) => `
    <article class="course" data-course="${c.id}">
      <div class="top"''', 1)
# 删除原有的 cards 定义（生成于过滤之后）
old_cards = '''  const cards = d.items.map((c) => `
    <article class="course" data-course="${c.id}">'''
if old_cards in s:
    s = s.replace(old_cards, '''  const cards = items.map((c) => `
    <article class="course" data-course="${c.id}">''', 1)

# 头部右侧操作区
s = s.replace('''      <p class="tiny muted" style="margin-top:4px">
        红色标签 = 学完这门课能提升的能力（+N 分）；下方「学完预计」是按学科汇总的提分，例如 软件 +80
      </p></div></div>''','''      <p class="tiny muted" style="margin-top:4px">
        红色标签 = 学完这门课能提升的能力（+N 分）；下方「学完预计」是按学科汇总的提分，例如 软件 +80
      </p></div>
      <div class="row" style="gap:8px;align-items:center">
        <input class="input" id="crs-q" value="${esc(S.filter.q || "")}" placeholder="搜索课程名称 / 关键词" style="width:220px">
        <button class="btn" id="crs-search">搜索</button>
        <button class="btn ${S.courseMine ? "solid" : ""}" id="crs-mine">我的课程</button>
      </div></div>''', 1)

# 过滤按钮计数与空态
s = s.replace('''        <span class="tiny muted" style="align-self:center">共 ${d.items.length} 门</span>''','''        <span class="tiny muted" style="align-self:center">共 ${items.length} 门</span>''', 1)

# 绑定
s = s.replace('''  $$("[data-dom]").forEach((b) => b.onclick = () => { S.filter.domain = b.dataset.dom; render(); });
  $$("[data-course]").forEach((el) => el.onclick = () => { location.hash = "#/course/" + el.dataset.course; });''','''  $$("[data-dom]").forEach((b) => b.onclick = () => { S.filter.domain = b.dataset.dom; render(); });
  const cs = $("#crs-search");
  if (cs) {
    cs.onclick = () => { S.filter.q = $("#crs-q").value.trim(); S.courseMine = false; render(); };
    $("#crs-q").onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); cs.click(); } };
  }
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
  $$("[data-course]").forEach((el) => el.onclick = () => { location.hash = "#/course/" + el.dataset.course; });''', 1)

p.write_text(s, encoding="utf-8")
print("course search/join/mine")
