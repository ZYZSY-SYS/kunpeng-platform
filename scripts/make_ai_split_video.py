# -*- coding: utf-8 -*-
"""生成 AI 拆解功能演示视频（MP4）与演示文档配图。"""
import pathlib
import subprocess
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
SHOTS = ROOT / "docs" / "AI拆解演示"
OUT_MP4 = ROOT / "docs" / "AI拆解功能演示.mp4"
FONT = r"C:\Windows\Fonts\msyh.ttc"
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

W, H = 1280, 720
title_f = ImageFont.truetype(BOLD, 54)
sub_f = ImageFont.truetype(FONT, 32)
cap_f = ImageFont.truetype(BOLD, 26)
small_f = ImageFont.truetype(FONT, 20)

def fit(path: pathlib.Path) -> Image.Image:
    img = Image.open(path).convert("RGB")
    img.thumbnail((W, H), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), "white")
    canvas.paste(img, ((W - img.width) // 2, (H - img.height) // 2))
    return canvas

def caption(img: Image.Image, text: str) -> Image.Image:
    canvas = img.copy()
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, H - 78, W, H], fill=(20, 20, 20))
    d.text((28, H - 58), text, font=cap_f, fill="white")
    d.text((W - 170, H - 56), "鲲鹏人才培养平台", font=small_f, fill=(200, 200, 200))
    return canvas

def slide(title: str, subtitle: str, lines=None) -> Image.Image:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 96], fill=(199, 0, 11))
    d.text((48, 24), "鲲鹏创新人才培养平台", font=sub_f, fill="white")
    d.text((48, 170), title, font=title_f, fill=(26, 26, 26))
    d.text((48, 250), subtitle, font=sub_f, fill=(199, 0, 11))
    y = 330
    for line in (lines or []):
        d.ellipse([54, y + 12, 62, y + 20], fill=(199, 0, 11))
        d.text((78, y), line, font=sub_f, fill=(55, 55, 55))
        y += 58
    return img

frames = [
    slide("AI 拆解功能演示", "课程投稿 → 批量上传 / AI 拆解", ["按主题自动生成章节与课时结构", "生成后可改名、删除、调整课时类型"]),
    slide("功能入口", "课程投稿页 →「批量上传 / AI 拆解」", ["支持上传文档自动分章", "也支持按课程主题直接 AI 拆解"]),
    caption(fit(SHOTS / "00_editor.png"), "1. 打开课程投稿，填写课程主题与简介"),
    caption(fit(SHOTS / "01_batch_modal.png"), "2. 点击「批量上传 / AI 拆解」"),
    caption(fit(SHOTS / "02_ai_modal.png"), "3. 选择学时、难度、方向后生成拆解"),
    caption(fit(SHOTS / "03_ai_result.png"), "4. 自动生成章节与课时（视频/实验/文档）"),
    caption(fit(SHOTS / "04_applied_outline.png"), "5. 一键应用到草稿，可继续改名/删除/调整"),
    slide("发布与打通", "应用到草稿 → 发布课程/班级", ["教师端发布后，学生端课程资源可见", "课时支持视频、文档、习题、代码作业"]),
]

for i, f in enumerate(frames):
    f.save(SHOTS / f"frame_{i:02d}.png")

duration = "1/4"
ff = imageio_ffmpeg.get_ffmpeg_exe()
cmd = [ff, "-y", "-framerate", duration,
       "-i", str(SHOTS / "frame_%02d.png"),
       "-vf", "scale=1280:720", "-c:v", "libx264",
       "-pix_fmt", "yuv420p", "-r", "30", str(OUT_MP4)]
subprocess.run(cmd, check=True, capture_output=True)
print("saved", OUT_MP4, OUT_MP4.stat().st_size, "bytes")
