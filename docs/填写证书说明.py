# -*- coding: utf-8 -*-
import pathlib
from docx import Document

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
DOC = ROOT / "docs" / "课程实践报告_鲲鹏创新人才培养平台.docx"

mapping = {
    "（HTTPS，8030 端口），演示账号见 README。": "（HTTPS，8030 端口；自签证书，首次访问需点“继续访问”），演示账号见 README。",
    "8030 端口，HTTPS 访问；服务以 uvicorn 启动。": "8030 端口，HTTPS（自签证书，浏览器首次访问需确认继续）；服务以 uvicorn 启动。",
}

def repl(p):
    for run in p.runs:
        for old, new in mapping.items():
            if old in run.text:
                run.text = run.text.replace(old, new)

doc = Document(DOC)
for p in doc.paragraphs:
    repl(p)
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                repl(p)
doc.save(DOC)
print("docx updated")

readme = ROOT / "README.md"
s = readme.read_text(encoding="utf-8")
s = s.replace("- 部署方式：华为云 ECS；公网 IP 1.92.69.88；8030 端口；HTTPS 访问",
              "- 部署方式：华为云 ECS；公网 IP 1.92.69.88；8030 端口；HTTPS（自签证书）\n- 首次访问：浏览器提示证书不受信任时，点“高级 → 继续访问”")
readme.write_text(s, encoding="utf-8")
print("README updated")
