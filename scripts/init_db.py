"""建表 + 灌种子数据。

用法：
    python scripts/init_db.py            # 建表并灌数据
    python scripts/init_db.py --reset    # 删库重建
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from datetime import date, timedelta

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import func, select  # noqa: E402

from backend.app.core.db import SessionLocal, engine  # noqa: E402
from backend.app.core.security import hash_password  # noqa: E402
from backend.app.models import (  # noqa: E402
    Application, Badge, Base, Certificate, Chapter, Comment, Competency,
    CompetencyDep, Course, CourseCompetency, CourseDiscipline, Enrollment,
    Evidence, Job, JobRequirement, Lesson, LessonProgress, Milestone,
    AssignmentTemplate, ClassGroup, CourseAnnouncement, ClassMember, Conversation, CourseVideo, LabTask, LearningTask, Message,
    TaskSubmission,
    MilestoneRequirement, PathPlan, PlanTask, PointLog, Post, Project,
    ProjectCompetency, ProjectTask, QuizQuestion, Resource, Reward, Topic,
    TopicMember, User,
)
from backend.app.seeddata import (  # noqa: E402
    COMMUNITY, COMPETENCIES, COMP_DISCIPLINE, COURSES, COURSE_COMPETENCIES,
    COURSE_META, JOBS, MILESTONES, PROFILE_DEMO, PROJECTS, QUIZZES, RESOURCES,
    REWARDS, USERS, lesson_content,
)
from backend.app.services.competency import issue_badges, sync_course_evidence  # noqa: E402


def reset() -> None:
    url = str(engine.url)
    if url.startswith("sqlite"):
        p = pathlib.Path(url.replace("sqlite:///", ""))
        for f in (p, pathlib.Path(str(p) + "-journal"),
                  pathlib.Path(str(p) + "-wal"), pathlib.Path(str(p) + "-shm")):
            if f.exists():
                f.unlink()
    Base.metadata.drop_all(engine)


def seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User).limit(1)):
            print("[skip] 已有数据，重建请加 --reset")
            return

        # 用户
        users: dict[str, User] = {}
        points_demo = {"student01": 860, "student02": 120}
        for username, pwd, name, role, school, major, grade in USERS:
            lv, primary, secondary = PROFILE_DEMO.get(username, ("", None, ""))
            u = User(username=username, password_hash=hash_password(pwd), real_name=name,
                     role_code=role, school=school, major=major, grade=grade,
                     level=lv, primary_discipline=primary, secondary=secondary,
                     points=points_demo.get(username, 0),
                     email=f"{username}@kunpeng-demo.edu.cn")
            db.add(u)
            users[username] = u
        db.flush()

        # 演示消息：学生 ↔ 老师 / 企业
        def _conv(a, b):
            aa, bb = (a.id, b.id) if a.id < b.id else (b.id, a.id)
            c = Conversation(user_a_id=aa, user_b_id=bb)
            db.add(c)
            db.flush()
            return c

        c1 = _conv(users["student01"], users["teacher01"])
        db.add(Message(conversation_id=c1.id, sender_id=users["teacher01"].id,
                       content="张明你好，这周的迁移实验记得先看依赖清单，有问题随时问我。"))
        db.add(Message(conversation_id=c1.id, sender_id=users["student01"].id,
                       content="收到老师，我今晚把实验环境跑起来。"))
        c2 = _conv(users["student01"], users["hr01"])
        db.add(Message(conversation_id=c2.id, sender_id=users["hr01"].id,
                       content="看到你投了云平台运维岗位，简历里可以补一下容器化项目经历。"))
        db.flush()

        # 能力项与依赖
        comp_id: dict[str, int] = {}
        for i, (code, domain, title, level, desc, _) in enumerate(COMPETENCIES, start=1):
            c = Competency(code=code, domain=domain, title=title, level=level,
                           discipline=COMP_DISCIPLINE.get(code, "软件"),
                           description=desc, sort=i)
            db.add(c)
            db.flush()
            comp_id[code] = c.id
        for code, _, _, _, _, prereqs in COMPETENCIES:
            for p in prereqs:
                db.add(CompetencyDep(competency_id=comp_id[code], requires_id=comp_id[p]))
        db.flush()

        # 课程 / 章节 / 课时 / 能力贡献
        course_by_code: dict[str, Course] = {}
        lesson_total = 0
        for spec in COURSES:
            meta = COURSE_META.get(spec["code"], {"level": "入门", "disciplines": ["软件"]})
            c = Course(code=spec["code"], title=spec["title"], subtitle=spec["subtitle"],
                       domain=spec["domain"], kind=spec["kind"],
                       course_level=meta["level"], hours=spec["hours"],
                       emoji=spec["emoji"], color_from=spec["from"], color_to=spec["to"],
                       summary=spec["summary"], outcomes=spec["outcomes"],
                       teacher_id=users["teacher01"].id if spec["domain"] in ("系统", "迁移", "性能")
                       else users["teacher02"].id,
                       status="published")
            db.add(c)
            db.flush()
            course_by_code[spec["code"]] = c

            for ci, (ch_title, ch_sum, lessons) in enumerate(spec["chapters"], start=1):
                ch = Chapter(course_id=c.id, title=ch_title, summary=ch_sum, sort=ci)
                db.add(ch)
                db.flush()
                for li, (title, kind, minutes) in enumerate(lessons, start=1):
                    db.add(Lesson(course_id=c.id, chapter_id=ch.id, title=title,
                                  kind=kind, duration_min=minutes, sort=li,
                                  content=lesson_content(spec["title"], ch_title, ch_sum,
                                                         title, kind, minutes)))
                    lesson_total += 1
            for code, weight in COURSE_COMPETENCIES[spec["code"]]:
                db.add(CourseCompetency(course_id=c.id, competency_id=comp_id[code], weight=weight))
            for disc in meta["disciplines"]:
                db.add(CourseDiscipline(course_id=c.id, discipline=disc))
        db.flush()

        # 随堂测验题
        quiz_total = 0
        for code, items in QUIZZES.items():
            c = course_by_code[code]
            lessons = db.scalars(select(Lesson).where(Lesson.course_id == c.id)
                                 .order_by(Lesson.chapter_id, Lesson.sort)).all()
            for q in items:
                idx = q["lesson"]
                if idx >= len(lessons):
                    continue
                db.add(QuizQuestion(lesson_id=lessons[idx].id,
                                    competency_id=comp_id.get(q["comp"]),
                                    stem=q["stem"],
                                    options=json.dumps(q["options"], ensure_ascii=False),
                                    answer=str(q["answer"]),
                                    explanation=q["explain"], sort=1))
                quiz_total += 1
        db.flush() 

        # 扩充题库到 200：用课程 / 章节 / 课时自动生成理解题
        import random
        random.seed(2026)
        target = 200
        if db.query(QuizQuestion).count() < target:
            all_lessons = db.scalars(select(Lesson).order_by(Lesson.id)).all()
            chapters_by_id = {x.id: x for x in db.scalars(select(Chapter)).all()}
            courses_by_id = {x.id: x for x in db.scalars(select(Course)).all()}
            course_titles = [c.title for c in courses_by_id.values()]
            chapter_titles = [c.title for c in chapters_by_id.values()]
            seen = {q.stem for q in db.scalars(select(QuizQuestion)).all()}
            items = []
            for ls in all_lessons:
                c = courses_by_id.get(ls.course_id)
                if not c:
                    continue
                others = [t for t in course_titles if t != c.title][:3]
                opts = [others[0], c.title] + others[1:]
                items.append((f"「{ls.title}」属于下面哪门课程？", opts,
                              1, f"它属于《{c.title}》", ls.id))
            for ls in all_lessons:
                c = courses_by_id.get(ls.course_id)
                ch = chapters_by_id.get(ls.chapter_id)
                if not c or not ch:
                    continue
                others = [t for t in chapter_titles if t != ch.title][:3]
                opts = [others[0], ch.title] + others[1:]
                items.append((f"《{c.title}》中「{ls.title}」这一节属于哪一章？", opts,
                              1, f"它在「{ch.title}」里", ls.id))
            need = max(0, target - db.query(QuizQuestion).count())
            for stem, opts, ans, expl, lid in items[:need]:
                if stem in seen:
                    continue
                seen.add(stem)
                db.add(QuizQuestion(lesson_id=lid, competency_id=None, stem=stem,
                                    options=json.dumps(opts, ensure_ascii=False),
                                    answer=str(ans), explanation=expl, sort=2))
            db.flush()


        # 学习资源（挂能力项）
        resource_total = 0
        for code, items in RESOURCES.items():
            for i, (provider, kind, title, url, level, note) in enumerate(items):
                db.add(Resource(competency_id=comp_id[code], title=title, url=url,
                                kind=kind, provider=provider, level=level,
                                note=note, sort=i))
                resource_total += 1
        db.flush()

        # 里程碑
        for code, title, level, emoji, hint, desc, reqs in MILESTONES:
            ms = Milestone(code=code, title=title, level=level, emoji=emoji,
                           cert_hint=hint, description=desc)
            db.add(ms)
            db.flush()
            for ccode, score in reqs:
                db.add(MilestoneRequirement(milestone_id=ms.id,
                                            competency_id=comp_id[ccode],
                                            required_score=score))

        # 岗位
        for title, company, city, smin, smax, edu, exp, tags, desc, hr, reqs in JOBS:
            j = Job(title=title, company=company, city=city, salary_min=smin, salary_max=smax,
                    education=edu, experience=exp, tags=tags, description=desc,
                    hr_name=hr, status="open", created_by=users["hr01"].id)
            db.add(j)
            db.flush()
            for ccode, score in reqs:
                db.add(JobRequirement(job_id=j.id, competency_id=comp_id[ccode],
                                      required_score=score))
        db.flush()

        # 演示进度
        def complete(username: str, code: str) -> None:
            u = users[username]
            c = course_by_code[code]
            lessons = db.scalars(select(Lesson).where(Lesson.course_id == c.id)
                                 .order_by(Lesson.chapter_id, Lesson.sort)).all()
            db.add(Enrollment(user_id=u.id, course_id=c.id, progress=100, status="finished",
                              last_lesson_id=lessons[-1].id))
            for ls in lessons:
                db.add(LessonProgress(user_id=u.id, course_id=c.id, lesson_id=ls.id))
            db.flush()
            db.refresh(c)
            sync_course_evidence(db, u, c)

        def partial(username: str, code: str, n: int) -> None:
            u = users[username]
            c = course_by_code[code]
            lessons = db.scalars(select(Lesson).where(Lesson.course_id == c.id)
                                 .order_by(Lesson.chapter_id, Lesson.sort)).all()
            pct = round(n / len(lessons) * 100)
            db.add(Enrollment(user_id=u.id, course_id=c.id, progress=pct,
                              status="learning", last_lesson_id=lessons[n - 1].id))
            for ls in lessons[:n]:
                db.add(LessonProgress(user_id=u.id, course_id=c.id, lesson_id=ls.id))
            db.flush()

        complete("student01", "K-C1")
        complete("student01", "K-C2")
        partial("student01", "K-C6", 4)
        complete("student02", "K-C4")
        partial("student02", "K-C5", 0)

        # 教师认定的一条证据（演示 manual 来源）
        db.add(Evidence(user_id=users["student01"].id,
                        competency_id=comp_id["KP-PERF-03"],
                        source_type="manual", source_id=1, weight=30,
                        note="《C1 实验报告》由教师认定，具备方案表达能力", verified=1))

        applications = [
            ("student01", 1, "面试中", "已完成 C1/C2，C6 学习中", "3/4"),
            ("student02", 3, "已投递", "openGauss 学完一轮，想补高可用", "2/3"),
        ]
        for username, job_id, status, note, snap in applications:
            db.add(Application(user_id=users[username].id, job_id=job_id, status=status,
                               note=note, match_snapshot=snap))

        # AI 助教账号（社区自动答疑用，不用于登录演示）
        if not db.scalar(select(User).where(User.username == "ai_assistant")):
            db.add(User(username="ai_assistant", password_hash=hash_password("Ai@2026"),
                     real_name="AI 助教", role_code="assistant", school="平台"))

        # 证书/作品证据（一个待审核、一个已通过）
        db.add(Certificate(user_id=users["student02"].id, competency_id=comp_id["KP-HW-01"],
                           title="鲲鹏服务器硬件实操证书", url="https://www.hikunpeng.com/cn",
                           kind="cert", weight=20, status="pending",
                           note="实验课结业证明，附证书编号"))
        db.add(Certificate(user_id=users["student01"].id, competency_id=comp_id["KP-SW-01"],
                           title="GitHub 迁移练习仓库", url="https://github.com/",
                           kind="project", weight=15, status="approved",
                           note="含迁移脚本与 README，已由教师核对"))
        db.add(Evidence(user_id=users["student01"].id, competency_id=comp_id["KP-SW-01"],
                        source_type="certificate", source_id=1, weight=15,
                        note="作品证据：GitHub 迁移练习仓库", url="https://github.com/",
                        verified=1))

        # 每周学习任务（站内待办）
        today = date.today()
        tasks = [
            (1, "完成《应用 x86→鲲鹏迁移全流程》第 1-3 节", 6),
            (2, "完成《应用 x86→鲲鹏迁移全流程》第 4-6 节", 7),
            (3, "开始《项目实战：鲲鹏迁移交付》第 1 章", 7),
        ]
        for week_no, title, course_id in tasks:
            db.add(PlanTask(user_id=users["student01"].id, week_no=week_no, title=title,
                            course_id=course_id,
                            due_date=(today + timedelta(days=7 * week_no)).isoformat()))

        # 积分商城与初始流水（让已有积分有来源可查）
        for code, title, desc, cost, kind in REWARDS:
            db.add(Reward(code=code, title=title, desc=desc, cost=cost, kind=kind))
        for username, u in users.items():
            if u.points:
                db.add(PointLog(user_id=u.id, amount=u.points, reason="初始积分",
                                source="seed", balance=u.points))

        # 项目实战
        for spec in PROJECTS:
            p = Project(code=spec["code"], title=spec["title"], subtitle=spec["subtitle"],
                        scenario=spec["scenario"], difficulty=spec["difficulty"],
                        hours=spec["hours"], team_size=spec["team"], emoji=spec["emoji"],
                        tags=spec["tags"])
            db.add(p)
            db.flush()
            for i, (title, desc, deliverable) in enumerate(spec["tasks"], start=1):
                db.add(ProjectTask(project_id=p.id, order=i, title=title,
                                   desc=desc, deliverable=deliverable))
            for code, weight in spec["comps"]:
                db.add(ProjectCompetency(project_id=p.id, competency_id=comp_id[code],
                                         weight=weight))

        # 知识圈（任何用户可创建话题）
        for spec in COMMUNITY:
            owner = users[spec["owner"]]
            topic = Topic(owner_id=owner.id, title=spec["title"],
                          description=spec["desc"], emoji=spec["emoji"],
                          competency_id=comp_id.get(spec["competency"]),
                          tags=spec["tags"])
            db.add(topic)
            db.flush()
            members = {owner.id}
            db.add(TopicMember(topic_id=topic.id, user_id=owner.id, role="owner"))
            for p in spec["posts"]:
                author = users[p["author"]]
                if author.id not in members:
                    members.add(author.id)
                    db.add(TopicMember(topic_id=topic.id, user_id=author.id, role="member"))
                post = Post(topic_id=topic.id, author_id=author.id, content=p["content"],
                            competency_id=comp_id.get(spec["competency"]))
                db.add(post)
                db.flush()
                for c in p.get("comments", []):
                    cu = users[c["author"]]
                    if cu.id not in members:
                        members.add(cu.id)
                        db.add(TopicMember(topic_id=topic.id, user_id=cu.id, role="member"))
                    db.add(Comment(post_id=post.id, author_id=cu.id, content=c["content"]))

        # 课堂通知公告
        first_course = list(course_by_code.values())[0]
        db.add(CourseAnnouncement(course_id=first_course.id, teacher_id=users["teacher01"].id,
            title="学习须知", scope="统一发布",
            content="同学们好：欢迎学习本课程。课程按章节+实训组织，建议先看导论，再按目录完成每节课时。有任何问题可在互动讨论或消息里找老师。"))
        db.add(CourseAnnouncement(course_id=first_course.id, teacher_id=users["teacher01"].id,
            title="第一次课安排", scope="统一发布",
            content="本周开始第一次课：请先完成环境准备，并在课堂页完成签到。实验报告按课时要求提交。"))
        # 教师演示：作业库
        db.add(AssignmentTemplate(teacher_id=users["teacher01"].id,
            title="第 4 周实验提交", description="提交迁移实验截图和结论，附 1 页说明。",
            due_date="2026-12-28", points=10))
        db.add(AssignmentTemplate(teacher_id=users["teacher01"].id,
            title="openEuler 服务部署练习", description="完成 Nginx + 数据库服务的部署并提交配置文件。",
            due_date="2027-01-05", points=15))
        # 教师演示：班级（社会 / 在校）
        demo_c1 = ClassGroup(teacher_id=users["teacher01"].id, name="鲲鹏迁移·社会班", kind="social")
        demo_c2 = ClassGroup(teacher_id=users["teacher01"].id, name="鲲鹏迁移·在校班", kind="campus")
        db.add_all([demo_c1, demo_c2])
        db.flush()
        db.add(ClassMember(class_id=demo_c1.id, user_id=users["student01"].id))
        db.add(ClassMember(class_id=demo_c2.id, user_id=users["student02"].id))
        db.flush()
        # 教师演示：编程作业 + 示例提交（AI/人工批改演示）
        code_tpl = AssignmentTemplate(
            teacher_id=users["teacher01"].id,
            title="编程作业：统计字符", description="实现 count_chars(s)，返回每个字符出现次数；空字符串返回 {}。",
            points=15, kind="code", sandbox_task_id="SB-4")
        db.add(code_tpl)
        db.flush()
        code_task = LearningTask(teacher_id=users["teacher01"].id,
                                 title="编程作业：统计字符", class_id=demo_c1.id,
                                 course_id=demo_c1.course_id, due_date="2026-12-26",
                                 points=15, kind="code", sandbox_task_id="SB-4",
                                 description="实现 count_chars(s)，返回每个字符出现次数；空字符串返回 {}。")
        db.add(code_task)
        db.flush()
        db.add(TaskSubmission(task_id=code_task.id, student_id=users["student01"].id,
            content="用字典逐字符统计，已处理空字符串。",
            code="def count_chars(s):\n    d = {}\n    for ch in s:\n        d[ch] = d.get(ch, 0) + 1\n    return d\n",
            language="python", score=78, comment="思路正确，建议补充空字符串用例说明。"))
        db.add(TaskSubmission(task_id=code_task.id, student_id=users["student02"].id,
            content="用 count 统计每个字符。",
            code="def count_chars(s):\n    return {c: s.count(c) for c in s}\n",
            language="python"))
        db.flush()

        # 教师演示：学习任务 + 视频
        demo_course = db.scalar(select(Course).where(Course.title.like("%迁移%")))
        db.add(LearningTask(teacher_id=users["teacher01"].id,
                           title="完成迁移实验并提交截图",
                           description="在沙盒完成一次依赖扫描，把结果截图发到社区，老师会抽查。",
                           course_id=demo_course.id if demo_course else None,
                           due_date="2026-12-20", points=20))
        db.add(CourseVideo(teacher_id=users["teacher01"].id,
                           title="鲲鹏迁移：评估与依赖扫描演示",
                           description="演示 x86→鲲鹏迁移评估与依赖扫描的完整流程。",
                           url="/uploads/demo-kunpeng-migration.mp4"))
        db.commit()

        # 发徽章（学生已有能力若达标则自动发）
        for username in ("student01", "student02"):
            issue_badges(db, users[username])
        db.commit()


        # 真实工具实验任务（实验室中心）
        if not db.query(LabTask).count():
            lab_tasks = [
                dict(cat="network", title="小型企业网：VLAN + 网关 + 静态路由",
                     desc="用 eNSP / Packet Tracer 搭建两台 PC、交换机、路由器，配置 VLAN、网关与静态路由并验证互通。",
                     reqs=[
                         dict(label="上传拓扑工程文件", points=20, check=dict(type="file", ext=["topo", "pkt", "pka", "zip"])),
                         dict(label="拓扑搭建关键节点截图", points=15, check=dict(type="checkpoint", index=0)),
                         dict(label="VLAN / Trunk 配置截图", points=20, check=dict(type="checkpoint", index=1)),
                         dict(label="路由与网关配置截图", points=15, check=dict(type="checkpoint", index=2)),
                         dict(label="ping 连通性验证截图", points=15, check=dict(type="checkpoint", index=3)),
                         dict(label="说明包含 VLAN/路由/网关", points=15, check=dict(type="text", keywords=["vlan", "路由", "网关"])),
                         dict(label="面试需上传全程录屏", points=15, check=dict(type="recording")),
                     ],
                     cps=["拓扑搭建完成", "VLAN / Trunk 配置", "路由与网关配置", "ping 跨网段连通"],
                     formats=".topo / .pkt / .pka / .zip；4 张关键节点截图；配置文本；录屏（面试）"),
                dict(cat="computer_org", title="半加器 / 全加器电路（DS-VLAB / Logisim）",
                     desc="完成 1 位全加器电路，导出工程并截取电路连线与真值表。",
                     reqs=[
                         dict(label="上传电路工程", points=25, check=dict(type="file", ext=["circ", "zip", "v", "sv", "vhd"])),
                         dict(label="电路连线截图", points=20, check=dict(type="checkpoint", index=0)),
                         dict(label="真值表 / 波形截图", points=25, check=dict(type="checkpoint", index=1)),
                         dict(label="说明含门电路与进位", points=15, check=dict(type="text", keywords=["门", "进位"])),
                         dict(label="面试录屏", points=15, check=dict(type="recording")),
                     ],
                     cps=["电路连线完成", "真值表 / 波形验证"],
                     formats=".circ / .zip；2 张截图；说明；录屏（面试）"),
                dict(cat="hardware", title="智能小车电源与电机驱动原理图",
                     desc="用立创EDA / KiCad 设计电源与电机驱动原理图，导出工程、网表与截图。",
                     reqs=[
                         dict(label="上传 EDA 工程", points=25, check=dict(type="file", ext=["epro", "elibz", "kicad_sch", "kicad_pcb", "schdoc", "pcbdoc", "zip"])),
                         dict(label="原理图截图", points=20, check=dict(type="checkpoint", index=0)),
                         dict(label="网表文件", points=20, check=dict(type="file", ext=["net", "cir", "sp", "txt"])),
                         dict(label="器件与电源说明", points=15, check=dict(type="text", keywords=["电源", "驱动", "器件"])),
                         dict(label="面试录屏（软件全程）", points=20, check=dict(type="recording")),
                     ],
                     cps=["原理图完成", "封装/网表导出"],
                     formats=".epro / .kicad_sch / .SchDoc；网表 .net；截图；录屏（面试）"),
            ]
            for t in lab_tasks:
                db.add(LabTask(category=t["cat"], title=t["title"], description=t["desc"],
                               requirements_json=json.dumps(t["reqs"], ensure_ascii=False),
                               checkpoints_json=json.dumps(t["cps"], ensure_ascii=False),
                               formats=t["formats"], recording_required=1))
            db.commit()

        counts = {
            "用户": db.query(User).count(), "能力项": db.query(Competency).count(),
            "依赖": db.query(CompetencyDep).count(), "课程": db.query(Course).count(),
            "课时": db.query(Lesson).count(), "课程-能力映射": db.query(CourseCompetency).count(),
            "课程学科": db.query(CourseDiscipline).count(), "测验题": db.query(QuizQuestion).count(),
            "里程碑": db.query(Milestone).count(), "岗位": db.query(Job).count(),
            "岗位要求": db.query(JobRequirement).count(), "证据": db.query(Evidence).count(),
            "证书": db.query(Certificate).count(), "周任务": db.query(PlanTask).count(),
            "话题": db.query(Topic).count(), "帖子": db.query(Post).count(),
            "评论": db.query(Comment).count(),
            "积分权益": db.query(Reward).count(), "积分流水": db.query(PointLog).count(),
            "项目": db.query(Project).count(), "项目任务": db.query(ProjectTask).count(),
            "资源": db.query(Resource).count(), "徽章": db.query(Badge).count(),
        }
        print("[ok] 种子数据写入完成（课时 %d）：" % lesson_total)
        for k, v in counts.items():
            print(f"   - {k}: {v}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()
    if args.reset:
        reset()
    seed()
    return 0


if __name__ == "__main__":
    sys.exit(main())
