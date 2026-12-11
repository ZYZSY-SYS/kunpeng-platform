# -*- coding: utf-8 -*-
"""统一报告排版：字体、字号、行距、表格、页脚页码。"""
import pathlib
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
DOC = ROOT / "docs" / "课程实践报告_鲲鹏创新人才培养平台.docx"

doc = Document(DOC)

def set_run(run, name="宋体", size=12, bold=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)

def shade(cell, color="F2F2F2"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)

# ---------- 页面 ----------
for sec in doc.sections:
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.6)

# ---------- 正文段落 ----------
for p in doc.paragraphs:
    style = p.style.name
    text = p.text.strip()
    if not text and not p.runs:
        continue
    if style == "Heading 1":
        for r in p.runs:
            set_run(r, "黑体", 16, True)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.3
        p.paragraph_format.keep_with_next = True
    elif style == "Heading 2":
        for r in p.runs:
            set_run(r, "黑体", 14, True)
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.3
        p.paragraph_format.keep_with_next = True
    elif style == "List Bullet":
        for r in p.runs:
            set_run(r, "宋体", 12)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Cm(0.74)
        p.paragraph_format.space_after = Pt(2)
    elif text.startswith("表 ") or text.startswith("图 "):
        for r in p.runs:
            set_run(r, "宋体", 10.5)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.0
    elif text.startswith("# 启动后端"):
        for r in p.runs:
            set_run(r, "Consolas", 10.5)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.15
    elif "目    录" in text:
        for r in p.runs:
            set_run(r, "黑体", 16, True)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif text.startswith("说明：目录页码"):
        for r in p.runs:
            set_run(r, "宋体", 10)
        p.paragraph_format.first_line_indent = Cm(0)
    else:
        for r in p.runs:
            set_run(r, "宋体", 12)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.first_line_indent = Cm(0.85)
        p.paragraph_format.space_after = Pt(2)

# ---------- 表格 ----------
for t in doc.tables:
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = True
    for i, row in enumerate(t.rows):
        # 表头重复
        if i == 0:
            trPr = row._tr.get_or_add_trPr()
            if not trPr.find(qn("w:tblHeader")):
                th = OxmlElement("w:tblHeader")
                trPr.append(th)
        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                if i == 0:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs:
                    set_run(r, "黑体" if i == 0 else "宋体", 10.5, True if i == 0 else None)
            if i == 0:
                shade(cell)

# ---------- 页脚页码 ----------
def add_field(paragraph, instr):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText"); instr_el.set(qn("xml:space"), "preserve"); instr_el.text = instr
    fld_sep = OxmlElement("w:fldChar"); fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t"); txt.text = "1"
    fld_end = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin); run._r.append(instr_el)
    run._r.append(fld_sep); run._r.append(txt); run._r.append(fld_end)
    return run

for sec in doc.sections:
    footer = sec.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs:
        r.text = ""
    r1 = p.add_run("第 "); set_run(r1, "宋体", 9)
    add_field(p, "PAGE")
    r2 = p.add_run(" 页"); set_run(r2, "宋体", 9)

doc.core_properties.title = "鲲鹏创新人才培养平台 课程实践报告"
doc.core_properties.author = "第3组"
doc.save(DOC)
print("formatted", DOC)
