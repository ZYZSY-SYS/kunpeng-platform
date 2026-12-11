# -*- coding: utf-8 -*-
"""补充报告内容：权限矩阵、接口清单、阶段表、协作证据，满足正文页数。"""
import pathlib
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
DOC = ROOT / "docs" / "课程实践报告_鲲鹏创新人才培养平台.docx"
doc = Document(DOC)

def set_font(run, name="宋体", size=12, bold=False):
    run.font.name = name; run.font.size = Pt(size); run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)

def find_para(text_start):
    for p in doc.paragraphs:
        if p.text.strip().startswith(text_start):
            return p
    raise SystemExit("not found: " + text_start)

def insert_heading_before(ref, text, level=2):
    p = doc.add_paragraph(style="Heading 1" if level == 1 else "Heading 2")
    set_font(p.add_run(text), "黑体", 16 if level == 1 else 14, True)
    ref._element.addprevious(p._element)
    return p

def insert_para_before(ref, text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0.85)
    p.paragraph_format.line_spacing = 1.5
    set_font(p.add_run(text), "宋体", 12)
    ref._element.addprevious(p._element)
    return p

def insert_caption_before(ref, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(text), "宋体", 10.5)
    ref._element.addprevious(p._element)

def insert_table_before(ref, headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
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
    # 表后空行
    p = doc.add_paragraph()
    set_font(p.add_run(""), "宋体", 6)
    ref._element.addprevious(p._element)

# ---------- 第二章：新增（三）角色权限矩阵 ----------
ref = find_para("（三）AI 功能选了什么")
insert_heading_before(ref, "（三）角色权限矩阵", 2)
insert_para_before(ref, "角色不是页面上的按钮约定，而是接口层的强制校验：每个请求先解析 token 得到用户与角色，再按角色判断可访问的模块与数据范围。四类角色的权限边界见表 5。")
insert_caption_before(ref, "表 5  角色与权限矩阵")
insert_table_before(ref, ["角色", "可访问模块", "数据范围", "典型限制"], [
    ["学生", "课程、课堂、能力、岗位、实验、AI 面试、个人中心", "本人学习与投递数据", "不能进入教师/HR 端；不能看他人材料"],
    ["教师", "班级、课程投稿、作业、签到、学情、实验任务", "所带班级与所建课程", "不能发布岗位、不能看企业投递"],
    ["企业 HR", "岗位、投递、AI 面试发布、初筛、工程检测", "本企业岗位与投递", "不能改课程与班级"],
    ["管理员", "课程、班级、用户、资源、投递总览", "全量演示数据", "不参与具体教学与面试评分"],
])
# 旧（三）改（四）
old = find_para("（三）AI 功能选了什么")
for r in old.runs:
    if "（三）AI 功能" in r.text:
        r.text = r.text.replace("（三）AI 功能", "（四）AI 功能")

# ---------- 第三章：新增（四）接口与模块清单 ----------
ref = find_para("（四）AI 生成了什么")
insert_heading_before(ref, "（四）接口与模块清单", 2)
insert_para_before(ref, "后端按业务域拆成 30 个模块，共 157 个路由。表 6 列出主要模块与职责，完整接口可在 /docs 查看（FastAPI 自动生成）。")
insert_caption_before(ref, "表 6  主要接口模块与职责")
insert_table_before(ref, ["模块", "路由数", "主要职责"], [
    ["admin.py", "44", "教学/招聘后台：课程、班级、学员、投递、面试邀请"],
    ["courses.py", "11", "课程、章节、课时、进度、评论"],
    ["community.py", "8", "知识圈话题、帖子、评论"],
    ["messages.py", "8", "站内消息、会话"],
    ["projects.py", "8", "项目实战、任务、提交与审核"],
    ["interview.py", "7", "AI 面试：开始、作答、结束、报告"],
    ["hardware.py", "6", "实验任务、工程材料提交与 AI 检测"],
    ["interview_invites.py", "5", "企业邀请链接：生成、列表、开始"],
    ["jobs.py", "5", "岗位、匹配、投递"],
    ["其他 21 个模块", "55", "认证、能力、路径、测验、签到、资源等"],
])
old = find_para("（四）AI 生成了什么")
for r in old.runs:
    if "（四）AI 生成" in r.text:
        r.text = r.text.replace("（四）AI 生成", "（五）AI 生成")

# ---------- 第五章：新增（二）四阶段时间与产出 ----------
ref = find_para("（二）里程碑评审")
insert_heading_before(ref, "（二）四阶段时间与产出", 2)
insert_para_before(ref, "项目按四个阶段推进，每阶段结束都留下可演示的页面与接口，避免“最后一次性联调”。各阶段的主要产出见表 10。")
insert_caption_before(ref, "表 10  四个阶段的主要产出")
insert_table_before(ref, ["阶段", "目标", "主要产出", "验证方式"], [
    ["一", "能登录、能学课", "四类角色登录；课程/章节/课时/进度/测验", "手工走通学生主线"],
    ["二", "能教、能记能力", "班级、作业、签到；能力项与证据；课程—能力映射", "教师端建班发作业；证据分变化"],
    ["三", "能招、能匹配", "岗位发布、能力要求、匹配度、投递、HR 页面", "岗位详情看差距；投递记录"],
    ["四", "能面试、能上线", "AI 面试四方向、实验任务、邀请链接、华为云部署", "完整面试；公网访问"],
])
old = find_para("（二）里程碑评审")
for r in old.runs:
    if "（二）里程碑" in r.text:
        r.text = r.text.replace("（二）里程碑", "（三）里程碑")
old = find_para("（三）变更与风险")
for r in old.runs:
    if "（三）变更" in r.text:
        r.text = r.text.replace("（三）变更", "（四）变更")

# ---------- 第六章：新增（四）协作证据清单 ----------
ref = find_para("七、总结与反思")
insert_heading_before(ref, "（四）协作证据清单", 2)
insert_para_before(ref, "为了避免“口头说做了”，组内约定每条结论都要能指到具体位置。协作证据见表 12。")
insert_caption_before(ref, "表 12  协作证据清单")
insert_table_before(ref, ["证据类型", "位置/方式", "能证明什么"], [
    ["代码仓库", "https://github.com/ZYZSY-SYS/kunpeng-platform", "提交记录、文件版本、改动范围"],
    ["运行地址", "https://1.92.69.88:8030", "系统可访问、可现场演示"],
    ["页面截图", "docs/ppt截图/", "真实界面与交互结果"],
    ["测试记录", "pytest 输出（228 passed）", "功能回归与边界"],
    ["报告与 PPT", "docs/ 与 01-答辩材料/", "文档与答辩材料同步"],
])

doc.save(DOC)
print("content added", len(doc.paragraphs), "paragraphs", len(doc.tables), "tables")
