# -*- coding: utf-8 -*-
"""网站使用演示 + AI 拆解（含部署说明）视频。"""
import pathlib
import subprocess
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
SHOTS = ROOT / "docs" / "AI拆解演示"
OUT = ROOT / "docs" / "网站使用与AI拆解演示.mp4"
FONT = r"C:\Windows\Fonts\msyh.ttc"
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

W, H = 1280, 720
title_f = ImageFont.truetype(BOLD, 50)
sub_f = ImageFont.truetype(FONT, 30)
cap_f = ImageFont.truetype(BOLD, 25)
small_f = ImageFont.truetype(FONT, 19)


def fit(path):
    img = Image.open(path).convert("RGB")
    img.thumbnail((W, H), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), "white")
    canvas.paste(img, ((W - img.width) // 2, (H - img.height) // 2))
    return canvas


def caption(img, text):
    canvas = img.copy()
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, H - 74, W, H], fill=(20, 20, 20))
    d.text((26, H - 54), text, font=cap_f, fill="white")
    d.text((W - 190, H - 52), "鲲鹏人才培养平台", font=small_f, fill=(200, 200, 200))
    return canvas


def slide(title, subtitle, lines=None):
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 92], fill=(199, 0, 11))
    d.text((44, 22), "鲲鹏创新人才培养平台", font=sub_f, fill="white")
    d.text((44, 160), title, font=title_f, fill=(26, 26, 26))
    d.text((44, 236), subtitle, font=sub_f, fill=(199, 0, 11))
    y = 312
    for line in (lines or []):
        d.ellipse([50, y + 11, 58, y + 19], fill=(199, 0, 11))
        d.text((74, y), line, font=sub_f, fill=(55, 55, 55))
        y += 54
    return img


frames = [
    slide("网站使用演示", "学习端 · 教学端 · AI 拆解", ["演示地址 http://127.0.0.1:8030", "账号：student01 / teacher01（密码见文档）"]),
    slide("网站总览", "一个平台，两个入口", ["学习端 /：学生课程、练习、求职、个人中心", "教学端 /admin：教师概览、班级管理、课程投稿", "管理员：课程审核、用户与数据管理"]),
    caption(fit(SHOTS / "12_student_home.png"), "学习端首页：能力模型、培养方向、推荐岗位"),
    caption(fit(SHOTS / "13_student_courses.png"), "学习端课程：搜索、课程代码、我的课程、开始学习"),
    caption(fit(SHOTS / "14_student_course_detail.png"), "课程详情：简介、能力加分、目录、评价"),
    caption(fit(SHOTS / "10_admin_overview.png"), "教学端概览：人脸数据、课程、班级与提交"),
    caption(fit(SHOTS / "11_admin_classes.png"), "班级管理：学员进度、签到、作业与提醒"),
    caption(fit(SHOTS / "00_editor.png"), "课程投稿：填写主题、简介，上传资料"),
    caption(fit(SHOTS / "01_batch_modal.png"), "批量上传 / AI 拆解入口"),
    caption(fit(SHOTS / "02_ai_modal.png"), "AI 拆解：设置学时、难度、方向"),
    caption(fit(SHOTS / "03_ai_result.png"), "生成章节与课时（视频/实验/文档）"),
    caption(fit(SHOTS / "04_applied_outline.png"), "一键应用到草稿，可改名/删除/调整"),
    slide("AI 拆解怎么部署", "本地运行，无需外部模型", [
        "后端 FastAPI + SQLite，前端原生 HTML/CSS/JS",
        "拆解接口 /api/admin/courses/ai-split（规则引擎）",
        "启动：运行「启动项目.bat」，默认 8030 端口",
        "离线可用；后续可替换为大模型接口",
    ]),
    slide("发布后与学习端打通", "课程发布 → 学生可见 → 学习/作业/签到", ["教师发布课程与作业，学生在消息与课程中收到", "学时进度、作业提交、签到都回传教学端"]),
]

for i, f in enumerate(frames):
    f.save(SHOTS / f"wframe_{i:02d}.png")

ff = imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ff, "-y", "-framerate", "1/3.5", "-i", str(SHOTS / "wframe_%02d.png"),
                "-vf", "scale=1280:720", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-r", "30", str(OUT)], check=True, capture_output=True)
print("saved", OUT, OUT.stat().st_size, "bytes")
