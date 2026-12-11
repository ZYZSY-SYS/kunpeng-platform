# -*- coding: utf-8 -*-
"""生成《网站使用演示与 AI 拆解说明》Word 文档（含真实截图与部署说明）。"""
import pathlib
from docx import Document
from docx.shared import Inches, Pt

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
SHOTS = ROOT / "docs" / "AI拆解演示"
OUT = ROOT / "docs" / "网站使用演示与AI拆解说明.docx"

doc = Document()
st = doc.styles["Normal"]
st.font.name = "微软雅黑"
st.font.size = Pt(11)

doc.add_heading("鲲鹏创新人才培养平台", 0)
doc.add_heading("网站使用演示与 AI 拆解说明", 1)
doc.add_paragraph("演示地址：http://127.0.0.1:8030").italic = True
doc.add_paragraph("演示账号：teacher01 / Teacher@2026（教师端）　student01 / Student@2026（学习端）").italic = True
doc.add_paragraph("配套演示视频：docs/网站使用与AI拆解演示.mp4（约 49 秒，1280×720）")

doc.add_heading("一、两个入口", 1)
doc.add_paragraph("学习端：/ ，学生登录后进入课程、练习、求职、个人中心。", style="List Bullet")
doc.add_paragraph("教学端：/admin ，教师登录后进入概览、班级管理、课程投稿。", style="List Bullet")

doc.add_heading("二、网站总览", 1)
doc.add_heading("学习端", 2)
doc.add_paragraph("首页展示能力模型、培养方向与推荐岗位，顶部导航为：首页 · 课程 · 能力成长 · 练习 · 求职 · 资源社区。")
for img, cap in [("12_student_home.png", "学习端首页"),
                 ("13_student_courses.png", "课程资源：搜索 / 课程代码 / 我的课程"),
                 ("14_student_course_detail.png", "课程详情：简介、贡献能力、目录、评价")]:
    doc.add_paragraph(cap)
    p = SHOTS / img
    if p.exists():
        doc.add_picture(str(p), width=Inches(6.0))

doc.add_heading("教学端", 2)
doc.add_paragraph("教师登录 /admin：概览看整体数据，班级管理看学员进度、签到与作业，课程投稿发布课程。")
for img, cap in [("10_admin_overview.png", "教学端概览"),
                 ("11_admin_classes.png", "班级管理")]:
    doc.add_paragraph(cap)
    p = SHOTS / img
    if p.exists():
        doc.add_picture(str(p), width=Inches(6.0))

doc.add_heading("三、AI 拆解功能演示", 1)
doc.add_paragraph("入口：教学端 → 课程投稿 →「批量上传 / AI 拆解」。按课程主题、学时、难度自动生成章节与课时，生成后可一键应用到草稿，再改名、删除或调整。")
steps = [
    ("第 1 步：填写课程主题", "00_editor.png", "课程投稿页填写课程标题、简介，选择学科、难度与学时。"),
    ("第 2 步：打开拆解入口", "01_batch_modal.png", "点「批量上传 / AI 拆解」，可上传文件或进入 AI 拆解。"),
    ("第 3 步：设置拆解参数", "02_ai_modal.png", "输入课程主题与目标，选择学时、难度、方向，点「生成拆解」。"),
    ("第 4 步：查看生成结果", "03_ai_result.png", "自动生成章节和课时，包含课时类型与建议时长。"),
    ("第 5 步：应用到草稿", "04_applied_outline.png", "点「应用到草稿」，左侧大纲变成新结构，可继续改名、删除、加课时。"),
]
for title, img, desc in steps:
    doc.add_heading(title, 2)
    doc.add_paragraph(desc)
    p = SHOTS / img
    if p.exists():
        doc.add_picture(str(p), width=Inches(6.2))

doc.add_heading("四、AI 拆解的部署方式", 1)
doc.add_paragraph("AI 拆解是本地规则引擎，不依赖外部大模型或网络，部署在同一个 FastAPI 服务里。")
doc.add_paragraph("后端：Python FastAPI + SQLAlchemy + SQLite（db/kunpeng.db）。", style="List Bullet")
doc.add_paragraph("拆解接口：POST /api/admin/courses/ai-split，按主题、学时、难度、方向生成章节与课时。", style="List Bullet")
doc.add_paragraph("前端：原生 HTML/CSS/JS 单页应用，静态资源由同一服务挂载。", style="List Bullet")
doc.add_paragraph("启动：运行项目根目录「启动项目.bat」，默认 127.0.0.1:8030；离线可用。", style="List Bullet")
doc.add_paragraph("替换为大模型：保持 /api/admin/courses/ai-split 的入参与返回结构不变，替换内部生成逻辑即可。", style="List Bullet")

doc.add_heading("五、发布后与学习端打通", 1)
doc.add_paragraph("草稿确认后发布课程（教师发布为待审核，管理员上架）。学生端课程资源中出现该课程，可加入学习、进入课堂、签到、提交作业。")
doc.add_paragraph("课程内课时支持：视频、文档、随堂习题（选择题自动判分）、代码作业（沙盒运行）。", style="List Bullet")

doc.add_heading("六、学习端使用要点", 1)
doc.add_paragraph("登录：右上角「登录」，首次登录弹出学习目标引导（只提示一次）。")
doc.add_paragraph("课程：搜索课程名/关键词/课程代码；「我的课程」只看已加入课程；未加入也能开始学习并记录进度。")
doc.add_paragraph("课堂：通知公告、在线学习、在线签到（点击 / 二维码 / 位置，限时）、教学资料。")
doc.add_paragraph("练习：项目、编程练习（JS/Python 沙盒）、刷题。")
doc.add_paragraph("求职：岗位广场、联系 HR、投递、推荐、申请记录。")
doc.add_paragraph("个人中心：能力雷达、能力矩阵、证书/作品、消息（学习提醒、老师、企业）、作业提交与评分查看。")

doc.add_heading("七、常见问题", 1)
doc.add_paragraph("页面按钮无反应或样式旧：Ctrl+F5 强制刷新。")
doc.add_paragraph("服务打不开：运行项目根目录「启动项目.bat」，确认 8030 端口。")
doc.add_paragraph("数据说明：课程、岗位、企业为教学演示数据；AI 功能为规则生成，用于演示流程。")

doc.save(OUT)
print("saved", OUT, OUT.stat().st_size, "bytes")
