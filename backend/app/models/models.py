"""v2 领域模型：能力中心。

核心关系：课程 --贡献权重--> 能力项 --要求--> 岗位/里程碑
完成课程 → 生成证据 → 聚合为能力分数 → 判定里程碑/匹配岗位 → 生成路径
"""
from __future__ import annotations

from sqlalchemy import DateTime, Float, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    real_name: Mapped[str] = mapped_column(String(50))
    role_code: Mapped[str] = mapped_column(String(20), default="student")  # student/teacher/admin/hr
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    school: Mapped[str | None] = mapped_column(String(100), nullable=True)
    major: Mapped[str | None] = mapped_column(String(50), nullable=True)
    grade: Mapped[str | None] = mapped_column(String(20), nullable=True)
    points: Mapped[int] = mapped_column(Integer, default=0)
    # 学习起点与学科方向（多领域人才画像）
    level: Mapped[str] = mapped_column(String(20), default="")       # beginner / foundation / experienced
    primary_discipline: Mapped[str | None] = mapped_column(String(20), nullable=True)
    secondary: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 逗号分隔辅学科
    goal: Mapped[str | None] = mapped_column(String(30), nullable=True)       # 求职/考证/转岗/兴趣/竞赛
    weekly_hours: Mapped[int] = mapped_column(Integer, default=6)
    streak: Mapped[int] = mapped_column(Integer, default=0)
    onboard_done: Mapped[int] = mapped_column(Integer, default=0)
    best_streak: Mapped[int] = mapped_column(Integer, default=0)
    last_active_on: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Competency(Base):
    __tablename__ = "competencies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    domain: Mapped[str] = mapped_column(String(30), index=True)
    discipline: Mapped[str] = mapped_column(String(20), default="软件", index=True)
    title: Mapped[str] = mapped_column(String(80))
    level: Mapped[str] = mapped_column(String(10), default="基础")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)


class CompetencyDep(Base):
    __tablename__ = "competency_deps"
    __table_args__ = (UniqueConstraint("competency_id", "requires_id", name="uq_dep"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    requires_id: Mapped[int] = mapped_column(Integer, index=True)


class Course(Base):
    __tablename__ = "courses"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    subtitle: Mapped[str | None] = mapped_column(String(200), nullable=True)
    domain: Mapped[str] = mapped_column(String(30), index=True)
    kind: Mapped[str] = mapped_column(String(20), default="理论")
    course_level: Mapped[str] = mapped_column(String(10), default="入门")  # 入门/进阶/实战
    hours: Mapped[int] = mapped_column(Integer, default=20)
    emoji: Mapped[str | None] = mapped_column(String(8), nullable=True)
    color_from: Mapped[str | None] = mapped_column(String(16), nullable=True)
    color_to: Mapped[str | None] = mapped_column(String(16), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcomes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[str | None] = mapped_column(String(160), nullable=True)
    teacher_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="published")
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Chapter(Base):
    __tablename__ = "chapters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str | None] = mapped_column(String(300), nullable=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)


class Lesson(Base):
    __tablename__ = "lessons"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    chapter_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(150))
    kind: Mapped[str] = mapped_column(String(20), default="video")  # video/lab/quiz
    duration_min: Mapped[int] = mapped_column(Integer, default=20)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    quiz_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    sandbox_task_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    video_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    attachment_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    attachment_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)


class CourseCompetency(Base):
    __tablename__ = "course_competencies"
    __table_args__ = (UniqueConstraint("course_id", "competency_id", name="uq_course_comp"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    weight: Mapped[int] = mapped_column(Integer, default=20)   # 完成该课对该能力的贡献分
    note: Mapped[str | None] = mapped_column(String(120), nullable=True)


class CourseDiscipline(Base):
    """课程所属学科（多选）：软件 / AI / 硬件 / 系统云。"""
    __tablename__ = "course_disciplines"
    __table_args__ = (UniqueConstraint("course_id", "discipline", name="uq_course_disc"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    discipline: Mapped[str] = mapped_column(String(20), index=True)


class QuizQuestion(Base):
    """随堂测验题：挂在课时上，答对可生成测验证据。"""
    __tablename__ = "quiz_questions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(Integer, index=True)
    competency_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stem: Mapped[str] = mapped_column(Text)
    options: Mapped[str] = mapped_column(Text)          # JSON 数组
    answer: Mapped[str] = mapped_column(String(10))     # 选项下标，如 "0" 或 "0,2"
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    lesson_id: Mapped[int] = mapped_column(Integer, index=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    answers: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_enroll"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="learning")
    last_lesson_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    enrolled_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())
    finished_at: Mapped[str | None] = mapped_column(DateTime, nullable=True)


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_progress"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    lesson_id: Mapped[int] = mapped_column(Integer, index=True)
    done_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Evidence(Base):
    __tablename__ = "evidences"
    __table_args__ = (UniqueConstraint("user_id", "competency_id", "source_type", "source_id",
                                       name="uq_evidence_source"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    source_type: Mapped[str] = mapped_column(String(16))     # course / lesson / quiz / manual
    source_id: Mapped[int] = mapped_column(Integer)
    weight: Mapped[int] = mapped_column(Integer, default=0)
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    verified: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Certificate(Base):
    """证书 / 作品证据：学员提交，教师审核通过后生成能力证据。"""
    __tablename__ = "certificates"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(120))
    url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    kind: Mapped[str] = mapped_column(String(16), default="cert")   # cert/project/paper/route
    issuer: Mapped[str] = mapped_column(String(16), default="platform")  # platform/enterprise
    issuer_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    weight: Mapped[int] = mapped_column(Integer, default=20)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending/approved/rejected
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    reviewer_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())
    reviewed_at: Mapped[str | None] = mapped_column(DateTime, nullable=True)


class Milestone(Base):
    __tablename__ = "milestones"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    title: Mapped[str] = mapped_column(String(80))
    level: Mapped[str] = mapped_column(String(10), default="入门")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    cert_hint: Mapped[str | None] = mapped_column(String(60), nullable=True)
    emoji: Mapped[str | None] = mapped_column(String(8), nullable=True)


class MilestoneRequirement(Base):
    __tablename__ = "milestone_requirements"
    __table_args__ = (UniqueConstraint("milestone_id", "competency_id", name="uq_ms_req"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    milestone_id: Mapped[int] = mapped_column(Integer, index=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    required_score: Mapped[int] = mapped_column(Integer, default=70)


class Badge(Base):
    __tablename__ = "badges"
    __table_args__ = (UniqueConstraint("user_id", "milestone_id", name="uq_badge"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    milestone_id: Mapped[int] = mapped_column(Integer, index=True)
    criteria_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)
    issued_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    company: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(30))
    salary_min: Mapped[int] = mapped_column(Integer, default=0)
    salary_max: Mapped[int] = mapped_column(Integer, default=0)
    education: Mapped[str] = mapped_column(String(20), default="本科")
    experience: Mapped[str] = mapped_column(String(20), default="应届")
    tags: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    hr_name: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")
    course_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class JobRequirement(Base):
    __tablename__ = "job_requirements"
    __table_args__ = (UniqueConstraint("job_id", "competency_id", name="uq_job_req"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_id: Mapped[int] = mapped_column(Integer, index=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    required_score: Mapped[int] = mapped_column(Integer, default=70)
    weight: Mapped[int] = mapped_column(Integer, default=1)


class PathPlan(Base):
    __tablename__ = "path_plans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    target_type: Mapped[str] = mapped_column(String(16))     # job / milestone / combo
    target_id: Mapped[int] = mapped_column(Integer)
    mode: Mapped[str] = mapped_column(String(16), default="single")
    primary_disc: Mapped[str | None] = mapped_column(String(20), nullable=True)
    secondary_disc: Mapped[str | None] = mapped_column(String(50), nullable=True)
    depth_weight: Mapped[int] = mapped_column(Integer, default=70)
    weekly_hours: Mapped[int] = mapped_column(Integer, default=6)
    total_weeks: Mapped[int] = mapped_column(Integer, default=0)
    payload: Mapped[str | None] = mapped_column(Text, nullable=True)   # JSON 快照
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class PlanTask(Base):
    """路径拆出的周任务（站内待办）。"""
    __tablename__ = "plan_tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    plan_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    week_no: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(160))
    course_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lesson_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    done: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class PathStep(Base):
    __tablename__ = "path_steps"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(Integer, index=True)
    order: Mapped[int] = mapped_column(Integer, default=0)
    step_type: Mapped[str] = mapped_column(String(16))       # course / milestone
    ref_id: Mapped[int] = mapped_column(Integer)
    weeks: Mapped[int] = mapped_column(Integer, default=1)
    reason: Mapped[str | None] = mapped_column(String(300), nullable=True)


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("user_id", "job_id", name="uq_apply"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    job_id: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(20), default="已投递")
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    match_snapshot: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "target_type", "target_id", name="uq_fav"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    target_type: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    rating: Mapped[int] = mapped_column(Integer, default=5)
    content: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Resource(Base):
    """学习资源：挂在能力项下的外部链接（语法速查/官方文档/开源仓库/课程）。"""
    __tablename__ = "resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(120))
    url: Mapped[str] = mapped_column(String(300))
    kind: Mapped[str] = mapped_column(String(16), default="doc")  # syntax/doc/repo/course/blog
    provider: Mapped[str] = mapped_column(String(30), default="官方")
    level: Mapped[str] = mapped_column(String(10), default="入门")
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)


class Topic(Base):
    """知识圈：任何登录用户都可以创建自己的话题圈子。"""
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(String(300), nullable=True)
    emoji: Mapped[str | None] = mapped_column(String(8), default="💡")
    competency_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tags: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_public: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class TopicMember(Base):
    __tablename__ = "topic_members"
    __table_args__ = (UniqueConstraint("topic_id", "user_id", name="uq_topic_member"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    role: Mapped[str] = mapped_column(String(10), default="member")  # owner/member
    joined_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(Integer, index=True)
    author_id: Mapped[int] = mapped_column(Integer, index=True)
    content: Mapped[str] = mapped_column(Text)
    competency_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(Integer, index=True)
    author_id: Mapped[int] = mapped_column(Integer, index=True)
    content: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class PointLog(Base):
    """积分流水：让每一分都有来源，积分才有说服力。"""
    __tablename__ = "point_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    amount: Mapped[int] = mapped_column(Integer, default=0)
    reason: Mapped[str] = mapped_column(String(80))
    source: Mapped[str] = mapped_column(String(30), default="system")
    balance: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Reward(Base):
    """积分商城：积分可以兑换的权益（让积分"有用"）。"""
    __tablename__ = "rewards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    title: Mapped[str] = mapped_column(String(60))
    desc: Mapped[str | None] = mapped_column(String(200), nullable=True)
    cost: Mapped[int] = mapped_column(Integer, default=100)
    kind: Mapped[str] = mapped_column(String(20), default="perk")
    is_active: Mapped[int] = mapped_column(Integer, default=1)


class Redemption(Base):
    __tablename__ = "redemptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    reward_id: Mapped[int] = mapped_column(Integer, index=True)
    cost: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class QuizRoom(Base):
    """刷题房间：一人练习或两人 PK，同题同顺序。"""
    __tablename__ = "quiz_rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(8), unique=True, index=True)
    creator_id: Mapped[int] = mapped_column(Integer, index=True)
    topic_kind: Mapped[str] = mapped_column(String(20), default="all")  # all/discipline/course
    topic_ref: Mapped[str | None] = mapped_column(String(30), nullable=True)
    question_ids: Mapped[str] = mapped_column(Text)   # JSON 数组
    count: Mapped[int] = mapped_column(Integer, default=5)
    time_limit: Mapped[int] = mapped_column(Integer, default=0)  # 分钟，0=不限时
    status: Mapped[str] = mapped_column(String(12), default="waiting")  # waiting/done
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class QuizRoomPlayer(Base):
    __tablename__ = "quiz_room_players"
    __table_args__ = (UniqueConstraint("room_id", "user_id", name="uq_room_player"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    answers: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON {qid: index}
    score: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    seconds: Mapped[int] = mapped_column(Integer, default=0)
    done: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Project(Base):
    """项目实战：一个项目综合多个能力项，交付物通过后生成项目证据。"""
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(80))
    subtitle: Mapped[str] = mapped_column(String(120))
    scenario: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(10), default="进阶")
    hours: Mapped[int] = mapped_column(Integer, default=20)
    team_size: Mapped[str] = mapped_column(String(10), default="个人")
    emoji: Mapped[str] = mapped_column(String(8), default="🧪")
    tags: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="published")
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class ProjectTask(Base):
    __tablename__ = "project_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    order: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(100))
    desc: Mapped[str | None] = mapped_column(String(300), nullable=True)
    deliverable: Mapped[str] = mapped_column(String(120), default="提交链接或报告")


class ProjectCompetency(Base):
    __tablename__ = "project_competencies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    competency_id: Mapped[int] = mapped_column(Integer, index=True)
    weight: Mapped[int] = mapped_column(Integer, default=20)


class ProjectEnrollment(Base):
    __tablename__ = "project_enrollments"
    __table_args__ = (UniqueConstraint("user_id", "project_id", name="uq_project_enroll"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(12), default="joined")  # joined/submitted/approved/rejected
    score: Mapped[int] = mapped_column(Integer, default=0)
    reviewer_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class ProjectSubmission(Base):
    __tablename__ = "project_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    task_id: Mapped[int] = mapped_column(Integer, index=True)
    content: Mapped[str] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending/approved/rejected
    feedback: Mapped[str | None] = mapped_column(String(300), nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class InterviewSession(Base):
    """AI 面试：一次会话包含连续追问与评分报告。"""
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    job_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(12), default="active")  # active/done
    planned: Mapped[str | None] = mapped_column(Text, nullable=True)   # JSON 题目计划
    cur: Mapped[int] = mapped_column(Integer, default=0)
    score: Mapped[int] = mapped_column(Integer, default=0)
    report: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class InterviewTurn(Base):
    __tablename__ = "interview_turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(Integer, index=True)
    order: Mapped[int] = mapped_column(Integer, default=1)
    category: Mapped[str] = mapped_column(String(30), default="通用")
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_followup: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())

class Conversation(Base):
    """一对一会话：user_a_id < user_b_id 保证唯一。"""
    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("user_a_id", "user_b_id", name="uq_conv_pair"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_a_id: Mapped[int] = mapped_column(Integer, index=True)
    user_b_id: Mapped[int] = mapped_column(Integer, index=True)
    updated_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(Integer, index=True)
    sender_id: Mapped[int] = mapped_column(Integer, index=True)
    content: Mapped[str] = mapped_column(Text)
    attachment_url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    attachment_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    attachment_kind: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())
    read_at: Mapped[str | None] = mapped_column(DateTime, nullable=True)

class LearningTask(Base):
    """教师发布的学习任务（可挂课程，按截止日期提醒学生）。"""
    __tablename__ = "learning_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    course_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    class_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    points: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String(20), default="file")
    sandbox_task_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class CourseVideo(Base):
    """教师发布的视频内容。"""
    __tablename__ = "course_videos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(400))
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())

class ClassGroup(Base):
    """班级：社会班 / 在校班，可绑定一门课程。"""
    __tablename__ = "class_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int] = mapped_column(Integer, index=True)
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(20), default="campus")
    course_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class ClassMember(Base):
    __tablename__ = "class_members"
    __table_args__ = (UniqueConstraint("class_id", "user_id", name="uq_class_member"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    class_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    joined_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())

class TaskSubmission(Base):
    """学生作业提交（文字 + 文件/图片/视频）。"""
    __tablename__ = "task_submissions"
    __table_args__ = (UniqueConstraint("task_id", "student_id", name="uq_task_student"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(Integer, index=True)
    student_id: Mapped[int] = mapped_column(Integer, index=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    attachment_url: Mapped[str | None] = mapped_column(String(400), nullable=True)
    attachment_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    code: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class AssignmentTemplate(Base):
    """教师保存的作业模板，可多次发布到不同班级。"""
    __tablename__ = "assignment_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    points: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String(20), default="file")
    sandbox_task_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class CourseAnnouncement(Base):
    """课程通知公告（课堂页左栏）。"""
    __tablename__ = "course_announcements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    teacher_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(160))
    content: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(String(20), default="统一发布")
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class CourseCheckin(Base):
    """课堂签到：每人每课每天一次。"""
    __tablename__ = "course_checkins"
    __table_args__ = (UniqueConstraint("course_id", "user_id", "day", name="uq_checkin_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    day: Mapped[str] = mapped_column(String(10), index=True)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class CheckinSession(Base):
    """签到会话：点击 / 二维码 / 位置签到，可限时。"""
    __tablename__ = "checkin_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    class_id: Mapped[int] = mapped_column(Integer, index=True)
    course_id: Mapped[int] = mapped_column(Integer, index=True)
    teacher_id: Mapped[int] = mapped_column(Integer, index=True)
    mode: Mapped[str] = mapped_column(String(20), default="click")
    duration_min: Mapped[int] = mapped_column(Integer, default=30)
    location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    code: Mapped[str] = mapped_column(String(10), default="")
    open_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())
    close_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class HardwareSubmission(Base):
    """工程能力提交：电路图 / EDA / 网表 / 程序包，供 AI 检测与企业评审。"""
    __tablename__ = "hardware_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    job_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(120), default="硬件与代码提交")
    category: Mapped[str] = mapped_column(String(24), default="hardware")
    lab_task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checkpoints_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    mode: Mapped[str] = mapped_column(String(12), default="practice")
    task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    project_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    circuit_image: Mapped[str | None] = mapped_column(String(400), nullable=True)
    eda_file: Mapped[str | None] = mapped_column(String(400), nullable=True)
    netlist_file: Mapped[str | None] = mapped_column(String(400), nullable=True)
    program_file: Mapped[str | None] = mapped_column(String(400), nullable=True)
    recording: Mapped[str | None] = mapped_column(String(400), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    software: Mapped[str | None] = mapped_column(String(200), nullable=True)
    links: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="submitted")
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class InterviewInvite(Base):
    """企业 AI 面试邀请链接。"""
    __tablename__ = "interview_invites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    job_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    direction: Mapped[str] = mapped_column(String(30), default="network")
    title: Mapped[str] = mapped_column(String(120), default="企业 AI 面试")
    created_by: Mapped[int | None] = mapped_column(Integer, nullable=True)
    candidate_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    used_at: Mapped[str | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[str | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="open")
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())


class LabTask(Base):
    """真实工具实验任务：题干、需求评分点、关键节点截图、格式要求。"""
    __tablename__ = "lab_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category: Mapped[str] = mapped_column(String(24), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    requirements_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    checkpoints_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    formats: Mapped[str | None] = mapped_column(String(400), nullable=True)
    recording_required: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[str] = mapped_column(DateTime, server_default=func.now())
