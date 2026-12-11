"""AI 面试引擎：连贯题库、追问规则、规则评分与报告。"""
from __future__ import annotations

import json
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import (
    Course, CourseCompetency, InterviewSession, InterviewTurn, Job, JobRequirement,
    LabTask, User,
)
from ..services.competency import competency_index, job_match, score_map

# 题库：来自真实面经 + 通用追问；points 是评分要点（不出现在前端）
BANK = [
    {"cat": "开场", "q": "先做一个自我介绍：你的技术背景、做过什么、最擅长什么？",
     "points": ["项目", "技术栈", "负责", "擅长"], "follow": True},
    {"cat": "项目", "q": "挑一个你做得最深的项目：背景是什么，你负责哪部分，结果如何？",
     "points": ["背景", "职责", "难点", "结果", "数据"], "follow": True},
    {"cat": "工程", "q": "你用过的缓存/存储里，为什么选这个？遇到过什么问题，怎么解决的？",
     "points": ["选型", "场景", "问题", "解决"], "follow": True},
    {"cat": "架构", "q": "如果让你设计一个多 Agent 系统：怎么分工、怎么调度、消息怎么传？",
     "points": ["分工", "调度", "通信", "边界"], "follow": True},
    {"cat": "架构", "q": "会话记忆和全局记忆怎么区分？怎么避免串话和上下文丢失？",
     "points": ["会话", "全局", "隔离", "上下文"], "follow": True},
    {"cat": "架构", "q": "Agent 回答出现幻觉时，你知道哪些优化方式？",
     "points": ["检索", "约束", "校验", "评测"], "follow": True},
    {"cat": "Agent", "q": "你的 Agent 意图识别是怎么做的？规则和大模型分别负责什么？",
     "points": ["规则", "大模型", "兜底", "准确率"], "follow": True},
    {"cat": "Agent", "q": "你定义过哪些工具？工具很多时 Agent 怎么选？",
     "points": ["工具", "描述", "选择", "权限"], "follow": True},
    {"cat": "评测", "q": "怎么判断一个 Agent 好不好？你们看哪些指标？",
     "points": ["准确率", "完成率", "时延", "成本", "人工"], "follow": True},
    {"cat": "评测", "q": "讲一个你解决过的最难的 badcase：怎么发现、怎么定位、怎么修？",
     "points": ["现象", "定位", "原因", "修复", "验证"], "follow": True},
    {"cat": "工程", "q": "排序算法了解吗？快速排序和冒泡排序的区别，什么时候用哪个？",
     "points": ["复杂度", "稳定性", "场景", "分区"], "follow": False},
    {"cat": "工程", "q": "你用过哪些语言？Go 和你熟悉的 Java/Python 有什么不一样？",
     "points": ["并发", "类型", "gc", "生态"], "follow": False},
    {"cat": "协作", "q": "上一段经历里最困难的一件事是什么？你怎么解决的？",
     "points": ["困难", "行动", "结果", "复盘"], "follow": True},
    {"cat": "反问", "q": "最后，你有什么想问我们的？比如团队配置、技术栈、业务方向。",
     "points": ["团队", "技术", "业务", "成长"], "follow": False},
    {"cat": "编码", "q": "实现函数 countChars(s)：返回每个字符出现次数（对象）。例如 'aab' 返回 {a:2,b:1}。",
     "points": ["countChars"], "follow": False,
     "code": {"lang": "js", "fn": "countChars",
              "starter": "function countChars(s) {\n  // 在这里写代码，返回对象\n}\n",
              "tests": [{"args": ["aab"], "expect": {"a": 2, "b": 1}},
                        {"args": [""], "expect": {}},
                        {"args": ["aba"], "expect": {"a": 2, "b": 1}}]}},
]


DIRECTIONS = [
    {"key": "programming", "label": "编程能力",
     "resources": [
         {"name": "平台编程沙盒", "url": "/#/practice"},
         {"name": "Nandgame 门电路闯关", "url": "https://nandgame.com/"},
     ]},
    {"key": "computer_org", "label": "计算机组成原理",
     "resources": [
         {"name": "DS-VLAB 在线实验室", "url": "https://www.dsvlab.cn/vlab/vlab.html"},
         {"name": "实验指导书", "url": "https://www.dsvlab.cn/labmanual.html"},
     ]},
    {"key": "network", "label": "网络工程技术",
     "resources": [
         {"name": "eNSP 本地模拟器（E:\\eNSP）", "url": ""},
         {"name": "平台网络工程沙盒", "url": "/#/netsandbox"},
         {"name": "子网划分练习", "url": "https://subnettingpractice.com/"},
     ]},
    {"key": "hardware", "label": "硬件理解与画图",
     "resources": [
         {"name": "CircuitVerse 电路仿真", "url": "https://circuitverse.org/"},
         {"name": "Falstad 电路模拟", "url": "https://www.falstad.com/circuit/"},
         {"name": "DS-VLAB 虚拟实验室", "url": "https://www.dsvlab.cn/vlab/vlab.html"},
     ]},
]

DIRECTION_BANK = {
    "programming": [
        {"cat": "编程", "q": "讲讲你最近写的一个程序：输入输出是什么，你怎么设计数据结构？",
         "points": ["输入", "输出", "结构", "复杂度"], "follow": True},
        {"cat": "编程", "q": "一个列表里找重复元素，你会怎么写？时间复杂度是多少？",
         "points": ["哈希", "遍历", "复杂度"], "follow": False},
        {"cat": "编程", "q": "调试一个线上问题：你怎么定位、怎么验证修复？",
         "points": ["日志", "复现", "定位", "验证"], "follow": True},
        {"cat": "编码", "q": "实现函数 countChars(s)：返回每个字符出现次数（对象）。例如 'aab' 返回 {a:2,b:1}。",
         "points": ["countChars"], "follow": False,
         "code": {"lang": "js", "fn": "countChars",
                  "starter": "function countChars(s) {\n  // 在这里写代码，返回对象\n}\n",
                  "tests": [{"args": ["aab"], "expect": {"a": 2, "b": 1}},
                            {"args": [""], "expect": {}},
                            {"args": ["aba"], "expect": {"a": 2, "b": 1}}]}},
    ],
    "computer_org": [
        {"cat": "计组", "q": "CPU 执行一条指令分哪几个阶段？取指、译码、执行之间怎么衔接？",
         "points": ["取指", "译码", "执行", "时钟"], "follow": True},
        {"cat": "计组", "q": "Cache 为什么能提升性能？直接映射和组相联有什么区别？",
         "points": ["局部性", "映射", "命中", "替换"], "follow": True},
        {"cat": "计组", "q": "用门电路实现一个 1 位全加器，需要哪些门？进位怎么处理？",
         "points": ["异或", "与", "或", "进位"], "follow": False},
        {"cat": "计组", "q": "你在 DS-VLAB 上做过哪些实验？讲一个你搭过的电路。",
         "points": ["实验", "电路", "寄存器", "验证"], "follow": True},
    ],
    "network": [
        {"cat": "网络", "q": "TCP 三次握手为什么不是两次？TIME_WAIT 为什么要等 2MSL？",
         "points": ["握手", "确认", "超时", "TIME_WAIT"], "follow": True},
        {"cat": "网络", "q": "一个 C 类地址 /24 要划分成 4 个子网，掩码是多少？每个子网可用主机数是多少？",
         "points": ["掩码", "26", "子网", "主机数"], "follow": False},
        {"cat": "网络", "q": "VLAN 的作用是什么？Trunk 和 Access 端口的区别？跨交换机同 VLAN 怎么通？",
         "points": ["VLAN", "Trunk", "标签", "允许列表"], "follow": True},
        {"cat": "网络", "q": "PC 配置了 IP、掩码和网关，访问另一个网段时数据包怎么走？ARP 和路由各起什么作用？",
         "points": ["网关", "ARP", "路由", "下一跳"], "follow": True},
        {"cat": "网络", "q": "静态路由和默认路由的区别？什么时候必须写明细路由？",
         "points": ["静态", "默认", "优先级", "回程"], "follow": False},
        {"cat": "网络", "q": "DHCP 客户端从没有 IP 到拿到地址，中间经过哪些报文？如果拿到 169.254 说明什么？",
         "points": ["DISCOVER", "OFFER", "REQUEST", "ACK", "169.254"], "follow": True},
        {"cat": "网络", "q": "NAT 的作用和常见类型？企业出口做 SNAT 后，外部怎么访问内部服务器？",
         "points": ["SNAT", "DNAT", "端口", "映射"], "follow": True},
        {"cat": "网络", "q": "生成树 STP 解决什么问题？根桥、根端口、阻塞端口怎么选？",
         "points": ["环路", "根桥", "根端口", "阻塞"], "follow": True},
        {"cat": "网络", "q": "用户反馈「上不了网」：请按层次说你的排障顺序，会先看哪些命令或现象？",
         "points": ["物理", "IP", "DNS", "路由", "抓包"], "follow": True},
        {"cat": "网络", "q": "给你一个 50 人的小型办公网，请说一下 VLAN、网关、DHCP 和出口的规划思路。",
         "points": ["VLAN", "网段", "DHCP", "出口", "冗余"], "follow": True},
    ],
    "hardware": [
        {"cat": "硬件", "q": "给你一个需求要画数字电路图，你会先做哪几步？",
         "points": ["真值表", "化简", "门电路", "验证"], "follow": True},
        {"cat": "硬件", "q": "组合逻辑和时序逻辑的区别？触发器起什么作用？",
         "points": ["组合", "时序", "触发", "时钟"], "follow": True},
        {"cat": "硬件", "q": "用一个 4 位加法器和寄存器画一个累加器，数据通路怎么连？",
         "points": ["加法器", "寄存器", "数据通路", "控制"], "follow": True},
        {"cat": "硬件", "q": "你用过 CircuitVerse/Falstad/DS-VLAB 吗？画过什么电路？",
         "points": ["工具", "电路", "仿真", "结果"], "follow": False},
    ],
}


def pick_direction(direction: str) -> list[dict]:
    return DIRECTION_BANK.get(direction, [])

STRONG = ["首先", "其次", "然后", "最后", "因为", "所以", "结果", "数据", "复盘", "方案"]
WEAK_HINT = "回答有点短，能不能补充一个具体例子或数据？"


def _pick(db: Session, job: Job | None) -> list[dict]:
    plan = []
    plan.append(BANK[0])
    plan.append(BANK[1])
    if job:
        reqs = db.scalars(select(JobRequirement)
                          .where(JobRequirement.job_id == job.id)).all()
        comps = competency_index(db)
        for r in reqs[:2]:
            c = comps.get(r.competency_id)
            if not c:
                continue
            plan.append({
                "cat": "技术",
                "q": f"岗位要求「{c.title}」达到 {r.required_score} 分。"
                     f"请讲讲你对这项能力的理解，以及你实际怎么用它解决问题？",
                "points": [c.title[:2], "理解", "实践", "问题", "结果"],
                "follow": True,
            })
    pool = [b for b in BANK if b["cat"] in ("工程", "架构", "Agent", "评测")]
    random.shuffle(pool)
    for b in pool[:2]:
        plan.append(b)
    plan.append(next(b for b in BANK if b["cat"] == "编码"))  # 编程题
    plan.append(next(b for b in BANK if b["cat"] == "反问"))
    out = []
    for i, b in enumerate(plan, start=1):
        item = {"idx": i, "cat": b["cat"], "q": b["q"],
                "points": b["points"], "follow": b["follow"]}
        if "code" in b:
            item["code"] = b["code"]
        out.append(item)
    return out


def start(db: Session, user: User, job_id: int | None,
          direction: str = "") -> InterviewSession:
    job = db.get(Job, job_id) if job_id else None
    if direction:
        rows = pick_direction(direction)
        plan = list(rows)
        # 网络 / 计组 / 硬件：追加一道“真实工具实操”题（上传工程 + 节点截图），不考代码
        if direction in ("network", "computer_org", "hardware"):
            task = db.scalars(select(LabTask).where(LabTask.category == direction)
                              .order_by(LabTask.id)).first()
            if task:
                plan.append({
                    "cat": "实操", "q": f"实操任务：{task.title}\n{task.description or ''}\n"
                                        f"需上传：{task.formats or '工程文件 + 关键节点截图'}；面试需全程录屏。",
                    "points": [], "follow": False,
                    "lab": {"id": task.id, "title": task.title,
                            "requirements": json.loads(task.requirements_json or "[]"),
                            "checkpoints": json.loads(task.checkpoints_json or "[]"),
                            "formats": task.formats or ""},
                })
        label = next((d["label"] for d in DIRECTIONS if d["key"] == direction), direction)
        title = f"{label}面试" + (f" · {job.title}" if job else "")
    else:
        plan = _pick(db, job)
        title = (f"模拟面试 · {job.title}" if job else "综合模拟面试")
    s = InterviewSession(user_id=user.id, job_id=job_id, title=title,
                         planned=json.dumps(plan, ensure_ascii=False), cur=0)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def public_question(plan: list[dict], idx: int, total: int) -> dict:
    q = plan[idx]
    out = {"idx": idx + 1, "total": total, "cat": q["cat"], "q": q["q"]}
    if "code" in q:
        out["code"] = q["code"]
    return out


def grade(answer: str, points: list[str]) -> tuple[int, str, list[str]]:
    a = (answer or "").strip()
    if not a:
        return 0, "没有作答。", points
    score = 50
    hit, miss = [], []
    for p in points:
        if p and p in a:
            hit.append(p)
        else:
            miss.append(p)
    score += min(32, 8 * len(hit))
    if len(a) >= 40:
        score += 10
    if len(a) >= 100:
        score += 10
    if len(a) >= 200:
        score += 5
    struct = sum(1 for w in STRONG if w in a)
    score += min(10, 5 * struct)
    if any(ch.isdigit() for ch in a):
        score += 3
    score = max(0, min(100, score))
    fb = []
    if hit:
        fb.append("提到了：" + "、".join(hit))
    if miss:
        fb.append("还缺：" + "、".join(miss))
    if len(a) < 60:
        fb.append("建议再具体一些，补充背景、做法和结果")
    if not any(ch.isdigit() for ch in a):
        fb.append("如果能给出数字或结果会更有说服力")
    return score, "；".join(fb) or "回答完整。", miss


def followup_for(answer: str, q: dict, already: bool) -> str | None:
    if already or not q.get("follow"):
        return None
    a = (answer or "").strip()
    if len(a) < 30:
        return "能补充一个具体例子吗？当时你是怎么做的？"
    for p in q["points"]:
        if p and p in a:
            return f"你刚才提到「{p}」，能展开讲讲具体怎么落地、结果如何吗？"
    return None


def report(db: Session, s: InterviewSession, user: User) -> dict:
    turns = db.scalars(select(InterviewTurn).where(InterviewTurn.session_id == s.id)
                       .order_by(InterviewTurn.id)).all()
    answered = [t for t in turns if t.score and not t.is_followup]
    avg = round(sum(t.score for t in answered) / len(answered)) if answered else 0
    cats: dict[str, list[int]] = {}
    for t in answered:
        cats.setdefault(t.category, []).append(t.score)
    by_cat = [{"cat": k, "score": round(sum(v) / len(v))} for k, v in cats.items()]
    strong = [t.question[:26] for t in answered if t.score >= 75][:3]
    weak = [{"q": t.question[:40], "score": t.score, "fb": t.feedback}
            for t in answered if t.score < 60][:3]
    courses, gaps = [], []
    matched = None
    if s.job_id:
        job = db.get(Job, s.job_id)
        if job:
            m = job_match(db, user, job)
            gaps = [{"title": r["title"], "have": r["have"],
                     "required": r["required"]} for r in m["requirements"]
                    if r["status"] != "已具备"][:3]
            seen = set()
            for c in m["gap_courses"]:
                if c.get("id") in seen:
                    continue
                seen.add(c.get("id"))
                courses.append({"id": c.get("id"), "title": c.get("title")})
            matched = m["match"]
    advice = ("表达有结构、有细节，继续保持。" if avg >= 75 else
              "回答还可以更具体：多用“背景-做法-结果”结构，补上数据和复盘。" if avg >= 55 else
              "先补齐基础：每个问题都按“是什么-怎么做-结果如何”回答，并准备 2 个能讲深的项目。")
    return {"score": avg, "by_category": by_cat, "strong": strong,
            "weak": weak, "advice": advice, "matched": matched,
            "gaps": gaps, "courses": courses,
            "turns": [{"order": t.order, "cat": t.category, "q": t.question,
                       "answer": t.answer, "score": t.score,
                       "feedback": t.feedback} for t in turns]}
