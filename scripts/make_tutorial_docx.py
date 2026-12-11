# -*- coding: utf-8 -*-
import pathlib
from docx import Document
from docx.shared import Pt

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
md = (ROOT / "docs" / "学习端使用教程.md").read_text(encoding="utf-8")
doc = Document()
style = doc.styles["Normal"]
style.font.name = "微软雅黑"
style.font.size = Pt(11)

for raw in md.splitlines():
    line = raw.rstrip()
    if not line.strip():
        continue
    if line.startswith("# "):
        doc.add_heading(line[2:].strip(), level=0)
    elif line.startswith("## "):
        doc.add_heading(line[3:].strip(), level=1)
    elif line.startswith("### "):
        doc.add_heading(line[4:].strip(), level=2)
    elif line.startswith("- "):
        doc.add_paragraph(line[2:].strip(), style="List Bullet")
    elif line.startswith("> "):
        p = doc.add_paragraph(line[2:].strip())
        p.runs[0].italic = True
    elif line[0].isdigit() and line[1:3] in (". ", "、"):
        doc.add_paragraph(line, style="List Number")
    else:
        doc.add_paragraph(line)

out = ROOT / "docs" / "学习端使用教程.docx"
doc.save(out)
print("saved", out, out.stat().st_size, "bytes")
