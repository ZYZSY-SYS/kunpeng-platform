# -*- coding: utf-8 -*-
"""继续补充正文：关键页面截图 + 测试覆盖矩阵，使正文达到 12 页以上。"""
import pathlib, re
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
DOC = ROOT / "docs" / "课程实践报告_鲲鹏创新人才培养平台.docx"
SHOTS = ROOT / "docs" / "ppt截图"
doc = Document(DOC)

def set_font(run, name="宋体", size=12, bold=False):
    run.font.name = name; run.font.size = Pt(size); run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)

def find_heading(text):
    for p in doc.paragraphs:
        if p.text.strip().startswith(text) and p.style.name.startswith("Heading"):
            return p
    raise SystemExit("heading not found: " + text)

def ins_heading(ref, text):
    p = doc.add_paragraph(style="Heading 2")
    set_font(p.add_run(text), "黑体", 14, True)
    ref._element.addprevious(p._element)

def ins_para(ref, text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0.85)
    p.paragraph_format.line_spacing = 1.5
    set_font(p.add_run(text), "宋体", 12)
    ref._element.addprevious(p._element)

def ins_caption(ref, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(text), "宋体", 10.5)
    ref._element.addprevious(p._element)

def ins_picture(ref, path, width_cm=14.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    ref._element.addprevious(p._element)

def ins_table(ref, headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ""
        set_font(c.paragraphs[0].add_run(h), "黑体", 10.5, True)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            set_font(cells[i].paragraphs[0].add_run(str(val)), "宋体", 10.5)
    ref._element.addprevious(t._tbl)
    sp = doc.add_paragraph(); set_font(sp.add_run(""), "宋体", 6)
    ref._element.addprevious(sp._element)

# ---------- 三（五）关键页面 ----------
ref = find_heading("（五）AI 生成了什么")
ins_heading(ref, "（五）关键页面与交互")
ins_para(ref, "平台页面按角色分为两套：学生端（app.html/app.js）与教学招聘端（admin.html/admin.js），共用同一套接口。图 1 与企业发布岗位相关，图 2 为 AI 面试入口。")
ins_picture(ref, SHOTS / "匹配2_企业发布_能力勾选与课程.png")
ins_caption(ref, "图 1  企业发布岗位：填写岗位、勾选能力要求、匹配课程")
ins_picture(ref, SHOTS / "08_AI面试.png")
ins_caption(ref, "图 2  AI 面试入口：方向选择与设备自检")

# ---------- 四（二）测试覆盖矩阵 ----------
ref = find_heading("（二）性能测试")
ins_heading(ref, "（二）测试覆盖矩阵")
ins_para(ref, "228 项用例按测试文件分布，覆盖重点模块。表 11 列出用例数较多的文件，完整清单可在 tests/ 目录查看。")
ins_caption(ref, "表 11  主要测试文件与用例数")
ins_table(ref, ["测试文件", "用例数", "覆盖内容"], [
    ["test_features.py", "16", "跨模块功能与页面链路"],
    ["test_jobs.py", "10", "岗位、匹配度、投递、撤销"],
    ["test_community.py", "10", "话题、加入、发帖、评论"],
    ["test_hr_portal.py", "10", "HR 权限、投递、初筛数据"],
    ["test_admin.py", "9", "后台课程/班级/学员/投递"],
    ["test_battle.py", "9", "刷题、建房、对战计分"],
    ["test_goals.py", "9", "学习目标、路径与积分"],
    ["test_resources.py", "9", "资源增删与学员可见性"],
    ["test_courses_video.py", "8", "课程视频、课时与进度"],
    ["test_path.py", "8", "路径算法与周次"],
    ["test_projects.py", "8", "项目报名、交付、审核"],
    ["test_auth.py", "7", "登录、注册、token 校验"],
    ["test_competency.py", "7", "能力聚合与证据口径"],
    ["test_agent.py", "7", "AI 助教回答与检索"],
    ["test_frontend.py", "7", "前端页面与静态资源"],
    ["其他 37 个文件", "84", "访谈、邀请、实验、签到、作业等"],
])

doc.save(DOC)
print("inserted body content")

# ---------- 统一表号/图号 ----------
doc = Document(DOC)
captions = [p for p in doc.paragraphs if re.match(r"^表\s*\d+", p.text.strip())]
for i, p in enumerate(captions, 1):
    old = re.match(r"^表\s*\d+", p.text.strip()).group(0)
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, f"表 {i}")
figs = [p for p in doc.paragraphs if re.match(r"^图\s*\d+", p.text.strip())]
for i, p in enumerate(figs, 1):
    old = re.match(r"^图\s*\d+", p.text.strip()).group(0)
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, f"图 {i}")

# 修正正文引用
fix = {
    "各阶段的主要产出见表 12。": "各阶段的主要产出见表 13。",
    "协作证据见表 14。": "协作证据见表 15。",
    "逐项留痕见表 10。": "逐项留痕见表 10。",
}
for p in doc.paragraphs:
    for r in p.runs:
        for a, b in fix.items():
            if a in r.text:
                r.text = r.text.replace(a, b)

# 旧（二）性能及后续小节顺延
renames = [("（二）性能测试", "（三）性能测试"), ("（三）3 个典型缺陷", "（四）3 个典型缺陷"),
           ("（四）怎么部署", "（五）怎么部署"), ("（五）验收结论", "（六）验收结论")]
for old, new in renames:
    for p in doc.paragraphs:
        if p.text.strip().startswith(old) and p.style.name.startswith("Heading"):
            for r in p.runs:
                if old in r.text:
                    r.text = r.text.replace(old, new)

doc.save(DOC)
print("renumbered", len(captions), len(figs))
