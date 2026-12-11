# -*- coding: utf-8 -*-
"""生成学习端使用演示 GIF（无 ffmpeg 环境下的简单视频）。"""
import pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(r"E:\通用文件夹\学习文件\2026.9-2027.2\实践课\project2-v2")
OUT = ROOT / "docs" / "学习端使用演示.gif"
FONT = r"C:\Windows\Fonts\msyh.ttc"
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

W, H = 1280, 720
title_f = ImageFont.truetype(BOLD, 52)
sub_f = ImageFont.truetype(FONT, 30)
body_f = ImageFont.truetype(FONT, 27)
small_f = ImageFont.truetype(FONT, 20)

SLIDES = [
    ("鲲鹏创新人才培养平台", "学习端使用教程", ["演示地址：http://127.0.0.1:8030", "演示账号：student01 / Student@2026", "课程、岗位等数据均为教学演示数据"]),
    ("1. 登录", "右上角点「登录」", ["输入 student01 / Student@2026", "首次登录会弹出学习目标引导（只提示一次）", "顶部导航：首页·课程·能力成长·练习·求职·资源社区"]),
    ("2. 课程资源", "找课、加入、开始学习", ["搜索：课程名 / 关键词 / 课程代码（如 K-C3）", "添加课程：输入老师给的课程代码，旁边可粘贴", "我的课程：只看已加入课程", "未加入也能点「开始学习」，自动记录进度"]),
    ("3. 课堂与签到", "进入课堂", ["通知公告：老师发布的课程通知", "在线学习：全部课时，点进入学习", "在线签到：点击 / 二维码（输入签到码）/ 位置签到，限时", "教学资料：老师上传的视频", "课时页文档支持在线查看和下载"]),
    ("4. 能力成长", "能力项与岗位方向", ["能力项：26 项能力，按学科筛选", "岗位方向：达标即获得可追溯徽章", "搜索框可搜能力项 / 岗位方向", "分数来自课程、测验、作业、项目证据"]),
    ("5. 练习", "三种练习方式", ["项目：交付物通过教师审核变成能力证据", "编程练习：JS 浏览器沙盒 / Python 服务端沙盒", "刷题：快速刷题或好友 PK", "练习通过会写入能力证据"]),
    ("6. 求职", "岗位、推荐与投递", ["岗位广场：按城市/关键词筛选", "岗位卡可直接「联系 HR」聊天", "岗位详情：能力差距、对应课程、投递", "求职推荐 / 求职申请：投递记录与状态"]),
    ("7. 个人中心与消息", "能力档案与作业", ["能力雷达 + 能力矩阵，按格子看强弱", "证书 / 作品：提交后教师审核计分", "右上角消息：学习提醒 / 老师 / 企业", "作业：文件作业上传附件，编程作业写代码运行后提交", "老师批改后显示分数与评语"]),
    ("8. 常见问题", "遇到问题怎么办", ["页面异常：Ctrl+F5 强制刷新", "打不开服务：运行「启动项目.bat」，端口 8030", "数据说明：课程/岗位/企业为演示数据", "更多细节见《学习端使用教程》文档"]),
]

frames = []
for idx, (title, subtitle, lines) in enumerate(SLIDES):
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 92], fill=(199, 0, 11))
    d.text((48, 20), "鲲鹏创新人才培养平台", font=sub_f, fill="white")
    d.text((48, 140), title, font=title_f, fill=(26, 26, 26))
    d.text((48, 214), subtitle, font=sub_f, fill=(199, 0, 11))
    y = 290
    for line in lines:
        d.ellipse([52, y + 12, 60, y + 20], fill=(199, 0, 11))
        d.text((76, y), line, font=body_f, fill=(55, 55, 55))
        y += 58
    d.text((48, H - 52), f"{idx + 1} / {len(SLIDES)}", font=small_f, fill=(150, 150, 150))
    d.text((W - 220, H - 52), "Ctrl+F5 可刷新页面", font=small_f, fill=(150, 150, 150))
    frames.append(img)

frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=3200, loop=0)
print("saved", OUT, OUT.stat().st_size, "bytes")
