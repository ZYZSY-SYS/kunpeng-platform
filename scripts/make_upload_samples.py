# -*- coding: utf-8 -*-
"""生成用于批量上传测试的课程文档（docx/pptx/pdf/zip）。"""
import pathlib
import shutil
import zipfile

from docx import Document
from docx.shared import Pt
from pptx import Presentation
from pptx.util import Inches, Pt as PPt
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
OUT = ROOT / "批量上传测试文档"
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)


def doc(title, sections, filename):
    d = Document()
    d.add_heading(title, level=0)
    d.add_paragraph("鲲鹏创新人才培养平台 · 课程投稿测试文档")
    for head, paras in sections:
        d.add_heading(head, level=1)
        for p in paras:
            d.add_paragraph(p)
    d.save(OUT / filename)


doc("鲲鹏迁移课程总纲（合并版）", [
    ("课程信息", ["课程名称：应用 x86→鲲鹏迁移全流程",
                "适用对象：具备 Linux 基础的在校生与社会学员",
                "建议学时：24 学时，其中理论 10 学时、实验 14 学时",
                "配套材料：本总纲、两章讲义、实验手册、课件汇总、学习指南 PDF"]),
    ("课程目标", ["能独立完成迁移评估与依赖扫描。",
                "掌握应用适配、编译工具链与性能验证方法。",
                "能输出迁移方案、验证报告与回滚预案。"]),
    ("章节安排", ["第一章 迁移评估与依赖分析（4 学时）",
                "第二章 环境与工具链准备（4 学时）",
                "第三章 应用适配与改造（6 学时）",
                "第四章 性能验证与压测（5 学时）",
                "第五章 上线切换与回滚（5 学时）"]),
    ("考核方式", ["过程考核 40%：每章实验与作业提交。",
                "结课考核 60%：完整迁移方案 + 验证报告。"]),
], "01_课程总纲_合并版.docx")

doc("第一章 迁移评估与依赖分析", [
    ("学习目标", ["理解 x86 与 ARM 架构差异对应用的影响。",
                "能使用依赖扫描工具梳理存量资产。",
                "能对风险分级并给出迁移优先级。"]),
    ("1.1 架构差异", ["指令集差异：x86 复杂指令集与 ARM 精简指令集的取舍。",
                  "内存模型差异会影响多线程程序的可见性与顺序。",
                  "字节序、对齐方式、原子操作实现需要逐项确认。"]),
    ("1.2 依赖扫描", ["先盘点二进制依赖与动态库，再扫描源码级依赖。",
                  "重点检查编译参数、内联汇编、SIMD 指令与第三方库架构支持。",
                  "输出依赖矩阵：组件、版本、架构支持、替换方案、风险等级。"]),
    ("1.3 风险分级与优先级", ["高风险：无 ARM 版本且替换成本高的核心组件。",
                        "中风险：有替代方案但需要改造接口的组件。",
                        "低风险：纯脚本、配置或已有 ARM 版本的组件。"]),
], "02_第一章_迁移评估讲义.docx")

doc("第二章 环境与工具链准备", [
    ("学习目标", ["能在 openEuler 上完成编译与运行环境准备。",
                "掌握交叉编译与本地编译的选择方法。",
                "能准备可复现的验证用例。"]),
    ("2.1 目标环境规划", ["确认操作系统版本、内核参数与依赖库版本。",
                    "规划 CPU、内存、磁盘与网络等资源规格。"]),
    ("2.2 工具链搭建", ["安装 GCC、Clang、CMake、Ninja 与调试工具。",
                    "检查 glibc 版本与 ABI 兼容性。",
                    "准备容器镜像作为可复现环境。"]),
    ("2.3 验证用例准备", ["从业务链路中挑选最小可验证场景。",
                    "为每个用例准备输入数据、期望输出与判定标准。"]),
], "03_第二章_环境准备讲义.docx")

doc("实验手册（合并版）", [
    ("实验一 依赖扫描与风险矩阵", ["步骤 1：收集应用二进制与依赖清单。",
                             "步骤 2：运行依赖扫描脚本，导出组件列表。",
                             "步骤 3：标注 ARM 架构支持情况与替换方案。",
                             "交付物：依赖矩阵表 + 风险分级说明。"]),
    ("实验二 编译与运行环境验证", ["步骤 1：在 openEuler 安装工具链。",
                             "步骤 2：编译示例服务并检查产物的架构信息。",
                             "步骤 3：运行冒烟测试并记录结果。",
                             "交付物：环境验证记录 + 产物架构截图。"]),
    ("实验三 应用适配与改造", ["步骤 1：定位兼容性问题并分类。",
                          "步骤 2：修改代码/配置并回归测试。",
                          "步骤 3：记录改造点与验证结论。",
                          "交付物：改造清单 + 回归测试报告。"]),
    ("实验四 性能验证与压测", ["步骤 1：制定基准测试方案与指标。",
                          "步骤 2：执行压测并采集数据。",
                          "步骤 3：定位瓶颈并复测。",
                          "交付物：压测报告 + 调优前后对比。"]),
], "04_实验手册_合并版.docx")

# PPT：多章节汇总
prs = Presentation()
slides = [
    ("应用 x86→鲲鹏迁移全流程", "课程课件汇总 · 鲲鹏创新人才培养平台"),
    ("课程地图", "评估 → 环境 → 适配 → 性能 → 上线"),
    ("迁移评估", "资产盘点、依赖扫描、风险分级、方案选型"),
    ("依赖扫描要点", "二进制依赖 / 源码依赖 / 第三方库架构支持"),
    ("环境准备", "openEuler 安装、工具链、可复现环境"),
    ("适配改造", "兼容性问题分类：指令集、库、配置、接口"),
    ("性能验证", "基准测试、瓶颈定位、调优前后对比"),
    ("上线与回滚", "灰度发布、数据校验、回滚预案"),
    ("实验安排", "四个实验：扫描、环境、适配、压测"),
    ("考核方式", "过程 40% + 结课 60%"),
    ("常见问题", "无 ARM 版本组件、内联汇编、动态库缺失"),
    ("参考资料", "openEuler 文档、鲲鹏迁移指南、课程资源库"),
]
for i, (title, body) in enumerate(slides, start=1):
    layout = prs.slide_layouts[1]
    s = prs.slides.add_slide(layout)
    s.shapes.title.text = title
    s.placeholders[1].text = body
    s.placeholders[1].text_frame.paragraphs[0].font.size = PPt(20)
prs.save(OUT / "05_课程课件_汇总.pptx")

# PDF：多页学习指南（Pillow 生成中文 PDF）
font_path = r"C:\Windows\Fonts\msyh.ttc"
title_font = ImageFont.truetype(font_path, 54)
body_font = ImageFont.truetype(font_path, 30)
pages = []
content = [
    ("学习指南（合并版）", [
        "本资料用于批量上传测试，共三页。",
        "第一页：课程介绍与学习路径。",
        "第二页：实验安排与提交要求。",
        "第三页：常见问题与联系方式。",
    ]),
    ("实验安排", [
        "实验一：依赖扫描与风险矩阵",
        "实验二：编译与运行环境验证",
        "实验三：应用适配与改造",
        "实验四：性能验证与压测",
        "所有实验需提交截图与说明文档。",
    ]),
    ("常见问题", [
        "Q1：没有 ARM 版本的组件怎么办？",
        "A：优先寻找替代组件，其次评估源码改造与自编译。",
        "Q2：实验环境从哪里获取？",
        "A：使用课程提供的镜像或按讲义自行搭建。",
        "Q3：作业如何提交？",
        "A：在平台作业页面提交文字说明与附件。",
    ]),
]
for title, lines in content:
    img = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(img)
    d.text((80, 90), title, fill=(180, 20, 20), font=title_font)
    y = 200
    for line in lines:
        d.text((80, y), line, fill=(40, 40, 40), font=body_font)
        y += 70
    pages.append(img)
pages[0].save(OUT / "06_学习指南.pdf", save_all=True, append_images=pages[1:], resolution=150)

# ZIP：多个文档组合
with zipfile.ZipFile(OUT / "07_资料打包.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in OUT.iterdir():
        if f.suffix in (".docx", ".pptx", ".pdf"):
            z.write(f, f.name)

for f in sorted(OUT.iterdir()):
    print(f"{f.name}\t{f.stat().st_size} bytes")
print("输出目录:", OUT)
