# -*- coding: utf-8 -*-
"""发布《新用户上手》课程（教师创建 + 管理员上架）。"""
import json
import pathlib
import urllib.request

BASE = "http://127.0.0.1:8030"


def api(path, method="GET", token=None, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode("utf-8"))


def login(u, p):
    return api("/api/auth/login", "POST", body={"username": u, "password": p})["access_token"]


content = {
    "ch1": """## 平台能帮你做什么

鲲鹏创新人才培养平台把“学课程、练能力、找工作”放在一个网站里：

- 课程：看视频、读文档、做随堂习题、交代码作业
- 课堂：老师发通知、发起签到、上传资料
- 能力：完成学习会形成能力证据，生成能力雷达图
- 练习：项目实战、编程练习、刷题
- 求职：岗位广场、联系企业 HR、投递与申请记录

## 怎么开始

1. 浏览器打开平台地址（老师会给你）
2. 右上角点「登录」，用老师发的账号登录
3. 顶部导航就是主要功能入口
""",
    "ch1b": """## 登录

点右上角「登录」，输入账号和密码。

- 演示账号：student01 / Student@2026
- 首次登录会弹出「学习目标」引导：选目标、每周投入、起点和方向
- 不想设置可以点「稍后」，之后不会再反复弹

## 顶部导航

- 首页：能力模型、培养方向、推荐岗位
- 课程：课程资源与我的课程
- 能力成长：能力项与岗位方向
- 练习：项目、编程练习、刷题
- 求职：岗位广场、推荐、申请
- 资源社区：学习资料与话题

## 个人中心

点右上角头像进入个人中心，可以看积分、能力雷达、能力矩阵、证书作品和消息。
""",
    "ch2": """## 找课与加入

在「课程」页：

- 搜索：输入课程名、关键词或课程代码（如 K-C3）
- 添加课程：点「＋ 添加课程」，输入老师给的课程代码
- 我的课程：只看自己已加入的课程

没加入也能点「开始学习」，系统会自动记录学习进度。

## 课程详情

课程卡片点进去可以看到简介、贡献能力、课程目录和学员评价。

## 课时学习

- 视频：直接播放
- 文档：可以在线看，也可以点「下载」保存
- 图文：按标题和段落阅读
- 随堂习题：选答案提交，自动判分
- 代码作业：在编辑器里写代码，点「运行代码」看用例结果
""",
    "ch2b": """## 进入课堂

课程详情里点「进入课堂」，可以看到：

- 通知公告：老师发布的课程通知
- 在线学习：全部课时入口
- 在线签到：点击签到 / 二维码签到 / 位置签到
- 教学资料：老师上传的视频

## 签到怎么点

- 点击签到：直接点「签到」按钮
- 二维码签到：输入老师给的签到码
- 位置签到：老师设置地点，到现场点签到

签到有截止时间，过期就不能签；每天只能签一次。
""",
    "ch3": """## 能力成长

「能力成长」页有两种视图：

- 能力项：26 项能力，可按学科筛选
- 岗位方向：一组能力达到阈值就达成，可「按此目标规划路径」

能力分数来自课程完成、测验、作业和项目证据，可以在个人中心反查。

## 练习

- 项目：完成交付物，教师审核后计入能力
- 编程练习：JS 在浏览器沙盒运行，Python 在服务端沙盒运行
- 刷题：快速刷题或好友 PK
""",
    "ch3b": """## 岗位广场

在「求职」页可以：

- 按城市、关键词筛选岗位
- 点岗位卡「联系 HR」直接聊天
- 打开岗位详情，看能力要求、差距、对应课程
- 投递岗位、生成达标路径

## 我的申请

「求职申请」里能看到投递记录和状态：已投递、已查看、面试中、已录用、未通过。

## 资源社区

资源页有学习资料，社区页可以加入话题、发帖、评论。
""",
    "ch4": """## 消息

右上角 💬 消息里有：

- 学习提醒：老师布置的作业、班级任务
- 老师 / 企业：一对一聊天，可以发图片、视频、文件

## 作业提交

在个人中心点「提交作业」，或者从消息里的提醒进入：

- 文件作业：填写说明 + 上传附件（图片 / 视频 / 文档）
- 编程作业：在代码编辑器里写代码，运行正确后提交
- 老师批改后能看到分数和评语

## 常见问题

- 页面没反应或样式旧：按 Ctrl+F5 强制刷新
- 打不开服务：确认老师已启动服务（8030 端口）
""",
}

quiz = {"questions": [
    {"stem": "登录后在哪里找课程？", "options": ["首页", "课程", "求职", "资源社区"], "answer": 1},
    {"stem": "二维码签到时需要输入什么？", "options": ["作业号", "签到码", "课程代码", "学号"], "answer": 1},
    {"stem": "编程作业提交前最好先做什么？", "options": ["直接提交", "运行代码看结果", "下载文档", "联系 HR"], "answer": 1},
]}

body = {
    "title": "新用户上手：鲲鹏平台使用指南",
    "domain": "系统",
    "kind": "理论",
    "hours": 2,
    "summary": "从登录、找课、课堂签到，到练习、求职、作业提交，十分钟学会用平台。",
    "chapters": [
        {"title": "第一章 认识平台", "lessons": [
            {"title": "1.1 平台能帮你做什么", "kind": "doc", "duration_min": 8, "content": content["ch1"]},
            {"title": "1.2 登录与导航", "kind": "doc", "duration_min": 8, "content": content["ch1b"]},
        ]},
        {"title": "第二章 课程与课堂", "lessons": [
            {"title": "2.1 找课、加入与学习", "kind": "doc", "duration_min": 10, "content": content["ch2"]},
            {"title": "2.2 进入课堂与签到", "kind": "doc", "duration_min": 10, "content": content["ch2b"]},
        ]},
        {"title": "第三章 能力、练习与求职", "lessons": [
            {"title": "3.1 能力成长与练习", "kind": "doc", "duration_min": 10, "content": content["ch3"]},
            {"title": "3.2 求职与资源社区", "kind": "doc", "duration_min": 10, "content": content["ch3b"]},
        ]},
        {"title": "第四章 个人中心与作业", "lessons": [
            {"title": "4.1 消息、作业与常见问题", "kind": "doc", "duration_min": 10, "content": content["ch4"]},
        ]},
        {"title": "第五章 自测", "lessons": [
            {"title": "5.1 新手自测（3 题）", "kind": "quiz", "duration_min": 5,
             "content": "完成 3 道选择题，检查你掌握了吗。",
             "quiz_json": json.dumps(quiz, ensure_ascii=False)},
        ]},
    ],
}

tk = login("teacher01", "Teacher@2026")
ak = login("admin", "Admin@2026")

existing = [c for c in api("/api/courses").get("items", [])
            if c["title"] == body["title"]]
if existing:
    cid = existing[0]["id"]
    print("course exists", cid, "status", existing[0].get("status"))
else:
    created = api("/api/admin/courses", "POST", token=tk, body=body)
    cid = created["id"]
    print("created course", cid)

api(f"/api/admin/courses/{cid}/status", "PATCH", token=ak, body={"status": "published"})
detail = api(f"/api/courses/{cid}")
print("published:", detail["course"]["title"] if "course" in detail else detail.get("title"))
print("lessons:", sum(len(ch["lessons"]) for ch in detail.get("chapters", [])))
