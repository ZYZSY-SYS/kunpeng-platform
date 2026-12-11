# -*- coding: utf-8 -*-
import pathlib
from docx import Document

URL = "https://1.92.69.88:8030/#/home"
ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
DOC = ROOT / "docs" / "课程实践报告_鲲鹏创新人才培养平台.docx"

mapping = {
    "【待填】": "苏康友",
    "已部署华为云：{待填访问地址}": f"已部署华为云：{URL}",
    "{待填华为云访问地址}": URL,
    "部署在华为云服务器：{待填：ECS 规格/系统/是否 Nginx 反向代理/端口/域名}。": "部署在华为云 ECS 上：公网 IP 1.92.69.88，8030 端口，HTTPS 访问；服务以 uvicorn 启动。",
    "华为云部署：{待填：访问地址、部署方式、端口、是否 HTTPS}。演示账号见 README。": f"华为云部署：{URL}（HTTPS，8030 端口），演示账号见 README。",
    "华为云访问地址与演示账号（待填）。": "华为云访问地址已可用；演示账号见 README（报告中不写明文密码）。",
    "部署地址：{待填华为云访问地址}": f"部署地址：{URL}",
    "已上线，地址待填": f"已上线：{URL}",
    "已上华为云，地址待填": "已上华为云，可访问",
    "已部署，公网地址与账号待补": "已部署，公网可访问",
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
# 表 1 部署行判定改为“达成”
for t in doc.tables:
    for row in t.rows:
        cells = row.cells
        if len(cells) >= 5 and "部署与访问" in cells[1].text:
            cells[4].text = "达成"

doc.save(DOC)
print("docx updated")

readme = ROOT / "README.md"
s = readme.read_text(encoding="utf-8")
s = s.replace("已部署到华为云服务器。正式地址与演示账号：", "已部署到华为云服务器。访问地址：")
s = s.replace("- 访问地址：`【待填：华为云公网地址】`", f"- 访问地址：<{URL}>")
s = s.replace("- 部署方式：`【待填：ECS 规格 / 系统 / 端口 / 是否 Nginx 反向代理 / HTTPS】`",
              "- 部署方式：华为云 ECS；公网 IP 1.92.69.88；8030 端口；HTTPS 访问")
readme.write_text(s, encoding="utf-8")
print("README updated")
