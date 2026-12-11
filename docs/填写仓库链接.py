# -*- coding: utf-8 -*-
import pathlib
from docx import Document

REPO = "https://github.com/ZYZSY-SYS/kunpeng-platform"
ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
DOC = ROOT / "docs" / "课程实践报告_鲲鹏创新人才培养平台.docx"

def repl_runs(paragraph, mapping):
    for run in paragraph.runs:
        for old, new in mapping.items():
            if old in run.text:
                run.text = run.text.replace(old, new)

mapping = {
    "（GitHub 待上传）": f"（{REPO}）",
    "GitHub 待上传": f"GitHub：{REPO}",
    "GitHub 地址待补": REPO,
    "GitHub 仓库上传与提交记录（待补链接）": f"GitHub 仓库上传与提交记录（{REPO}）",
    "仓库地址待补": REPO,
    "project2-v2/（GitHub 待上传）": f"project2-v2/（{REPO}）",
}

doc = Document(DOC)
for p in doc.paragraphs:
    repl_runs(p, mapping)
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                repl_runs(p, mapping)
doc.save(DOC)
print("docx updated")

readme = ROOT / "README.md"
s = readme.read_text(encoding="utf-8")
s = s.replace("## GitHub 上传\n\n仓库尚未上传（账号已注册，操作步骤）：",
              f"## GitHub 仓库\n\n已上传：<{REPO}>\n\n后续提交步骤：")
s = s.replace("- 上传后把仓库地址填回本文件与课程实践报告的【待填】处",
              f"- 仓库地址：<{REPO}>")
readme.write_text(s, encoding="utf-8")
print("README updated")
