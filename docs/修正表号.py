# -*- coding: utf-8 -*-
"""修正协作证据位置，统一表号并更新正文引用。"""
import pathlib, re
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
DOC = ROOT / "docs" / "课程实践报告_鲲鹏创新人才培养平台.docx"
doc = Document(DOC)
body = doc.element.body

def set_font(run, name="宋体", size=12, bold=False):
    run.font.name = name; run.font.size = Pt(size); run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)

# 1) 找到错插的“（四）协作证据清单”标题
wrong = None
for p in doc.paragraphs:
    if p.text.strip() == "（四）协作证据清单":
        wrong = p
        break
if wrong is not None:
    # 删除从该标题到“七、总结与反思”（目录条目）之前的全部元素
    children = list(body)
    start = children.index(wrong._element)
    end = None
    for i in range(start + 1, len(children)):
        el = children[i]
        if el.tag.endswith("}p"):
            texts = "".join(t.text or "" for t in el.iter(qn("w:t")))
            if texts.strip() == "七、总结与反思":
                end = i
                break
    if end is None:
        end = len(children)
    for el in children[start:end]:
        if el.tag.endswith("sectPr"):
            continue
        body.remove(el)
    print("removed wrong block, elements:", end - start)

# 2) 在真正的“七、总结与反思”一级标题前插入协作证据
ref = None
for p in doc.paragraphs:
    if p.text.strip() == "七、总结与反思" and p.style.name.startswith("Heading"):
        ref = p
        break
if ref is None:
    raise SystemExit("heading not found")

def ins_heading(text):
    p = doc.add_paragraph(style="Heading 2")
    set_font(p.add_run(text), "黑体", 14, True)
    ref._element.addprevious(p._element)

def ins_para(text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0.85)
    p.paragraph_format.line_spacing = 1.5
    set_font(p.add_run(text), "宋体", 12)
    ref._element.addprevious(p._element)

def ins_caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(text), "宋体", 10.5)
    ref._element.addprevious(p._element)

def ins_table(headers, rows):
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

ins_heading("（四）协作证据清单")
ins_para("为了避免“口头说做了”，组内约定每条结论都要能指到具体位置。协作证据见表 14。")
ins_caption("表 14  协作证据清单")
ins_table(["证据类型", "位置/方式", "能证明什么"], [
    ["代码仓库", "https://github.com/ZYZSY-SYS/kunpeng-platform", "提交记录、文件版本、改动范围"],
    ["运行地址", "https://1.92.69.88:8030", "系统可访问、可现场演示"],
    ["页面截图", "docs/ppt截图/", "真实界面与交互结果"],
    ["测试记录", "pytest 输出（228 passed）", "功能回归与边界"],
    ["报告与 PPT", "docs/ 与 01-答辩材料/", "文档与答辩材料同步"],
])
print("reinserted")

# 3) 统一表号
captions = []
for p in doc.paragraphs:
    m = re.match(r"^表\s*(\d+)", p.text.strip())
    if m:
        captions.append(p)
for i, p in enumerate(captions, 1):
    old = re.match(r"^表\s*\d+", p.text.strip()).group(0)
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, f"表 {i}")

# 4) 更新正文引用（按内容语义）
refs = {
    "结果见表 1。": "结果见表 2。",
    "具体见表 3。": "具体见表 4。",
    "规模见表 5，数字": "规模见表 7，数字",
    "见表 5。": "见表 6。",
    "逐项留痕见表 7。": "逐项留痕见表 10。",
    "见表 10。": "见表 12。",
    "见表 14。": "见表 14。",
    "表 6 列出": "表 9 列出",
    "见表 12。": "见表 12。",
}
for p in doc.paragraphs:
    for r in p.runs:
        for old, new in refs.items():
            if old in r.text:
                r.text = r.text.replace(old, new)

doc.save(DOC)
print("saved, captions:", len(captions))
