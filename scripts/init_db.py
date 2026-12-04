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

        db.commit()

        # 发徽章（学生已有能力若达标则自动发）
        for username in ("student01", "student02"):
            issue_badges(db, users[username])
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
