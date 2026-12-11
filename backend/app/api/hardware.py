"""工程能力提交：电路图 / EDA / 网表 / 程序包 + AI 检测评分。"""
from __future__ import annotations

import io
import json
import pathlib
import re
import zipfile

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.models import HardwareSubmission, Job, LabTask, User
from .deps import current_user, get_db, require_roles

router = APIRouter(prefix="/api/hardware", tags=["工程能力"])

UPLOADS = pathlib.Path(__file__).resolve().parents[2] / "static" / "uploads"


class SubmitIn(BaseModel):
    title: str = Field(default="硬件与代码提交", max_length=120)
    category: str = "hardware"
    lab_task_id: int | None = None
    mode: str = "practice"
    job_id: int | None = None
    task_id: int | None = None
    project_id: int | None = None
    circuit_image: str = ""
    eda_file: str = ""
    netlist_file: str = ""
    program_file: str = ""
    recording: str = ""
    checkpoints: list[str] = []
    description: str = ""
    software: str = ""
    links: str = ""


def _file(url: str) -> pathlib.Path | None:
    if not url or not url.startswith("/uploads/"):
        return None
    p = UPLOADS / pathlib.Path(url).name
    return p if p.exists() else None


def _read_text(path: pathlib.Path) -> str:
    try:
        data = path.read_bytes()
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = [n for n in z.namelist()
                         if n.lower().endswith((".net", ".txt", ".cir", ".sp", ".spice"))]
                if names:
                    return z.read(names[0]).decode("utf-8", "ignore")
                return ""
        for enc in ("utf-8", "gbk", "latin-1"):
            try:
                return data.decode(enc)
            except Exception:
                continue
    except Exception:
        return ""
    return ""


def _zip_names(path: pathlib.Path) -> list[str]:
    try:
        with zipfile.ZipFile(path) as z:
            return z.namelist()
    except Exception:
        return []


def _analyze(sub: HardwareSubmission, db: Session) -> dict:
    score = 0
    fb: list[str] = []
    dims = {"电路图": 0, "EDA源文件": 0, "网表": 0, "程序": 0, "文档": 0}

    if _file(sub.circuit_image):
        dims["电路图"] = 10
        score += 10
    else:
        fb.append("缺少电路预览图，建议上传 PNG/JPG/PDF 便于评审。")

    eda = _file(sub.eda_file)
    if eda:
        names = _zip_names(eda) if eda.suffix.lower() == ".zip" else [eda.name]
        has_eda = any(n.lower().endswith((".sch", ".kicad_sch", ".kicad_pcb", ".brd", ".dsn", ".schdoc"))
                      for n in names)
        dims["EDA源文件"] = 12 if has_eda else 6
        score += dims["EDA源文件"]
        if not has_eda:
            fb.append("EDA 压缩包里没有识别到原理图/PCB 文件（.sch/.kicad_sch/.brd 等）。")
    else:
        fb.append("未上传 EDA 源文件。")

    net = _file(sub.netlist_file)
    if net:
        text = _read_text(net)
        elements = len(re.findall(r"^\s*[RXCLQD]\w+", text, re.M)) or text.count("\n")
        dims["网表"] = 16 if elements >= 10 else 8
        score += dims["网表"]
        if elements < 10:
            fb.append(f"网表连接较少（识别到 {elements} 个元件/行），请确认是否导出完整。")
    else:
        fb.append("缺少网表文件，AI 无法核对连接关系。")

    prog = _file(sub.program_file)
    if prog:
        names = _zip_names(prog) if prog.suffix.lower() == ".zip" else [prog.name]
        cs = [n for n in names if n.lower().endswith((".c", ".h"))]
        dims["程序"] = 12 if cs else 5
        code = ""
        if prog.suffix.lower() == ".zip" and cs:
            try:
                with zipfile.ZipFile(prog) as z:
                    code = z.read(cs[0]).decode("utf-8", "ignore")
            except Exception:
                code = ""
        elif prog.suffix.lower() in (".c", ".h"):
            code = _read_text(prog)
        if code:
            if "main" in code:
                dims["程序"] += 6
            if code.count("{") == code.count("}"):
                dims["程序"] += 5
            else:
                fb.append("C 程序花括号不配对，可能存在语法问题。")
            if "#include" in code:
                dims["程序"] += 3
        score += dims["程序"]
        if not cs:
            fb.append("程序压缩包里没有 .c/.h 源文件，只能存档无法检测。")
    else:
        fb.append("未上传程序压缩包。")

    if getattr(sub, "recording", None):
        score += 6
        fb.append("已上传操作录屏，可核对制作过程。")
    else:
        fb.append("建议上传操作录屏（专业软件需全程录制）。")
    if sub.software:
        score += 4
        fb.append(f"使用工具：{sub.software}（已记录，可核对录屏）")
    if sub.links:
        score += 4
        fb.append("已附文件/图片链接。")

    desc = (sub.description or "").strip()
    dims["文档"] = 14 if len(desc) >= 80 else 8 if len(desc) >= 30 else 3 if desc else 0
    score += dims["文档"]
    keys = [k for k in ("电路", "器件", "连接", "芯片", "功能", "验证") if k in desc]
    if keys:
        score += min(9, len(keys) * 2)
        fb.append("说明覆盖：" + "、".join(keys) + "。")
    elif len(desc) < 30:
        fb.append("电路说明偏短，建议写清组成、关键器件与连接关系。")

    score = max(0, min(100, score))
    decision = "通过" if score >= 70 else "待完善" if score >= 45 else "不通过"
    if score >= 70:
        fb.append("材料较完整，可进入下一阶段或安排硬件面试。")
    return {"score": score, "decision": decision, "dimensions": dims,
            "feedback": fb, "summary": f"AI 工程检测 {score} 分（{decision}）"}


def _row(sub: HardwareSubmission) -> dict:
    return {"id": sub.id, "title": sub.title, "category": sub.category,
            "lab_task_id": sub.lab_task_id, "mode": sub.mode,
            "checkpoints": json.loads(sub.checkpoints_json or "[]"),
            "recording": sub.recording or "",
            "job_id": sub.job_id,
            "task_id": sub.task_id, "project_id": sub.project_id,
            "circuit_image": sub.circuit_image or "", "eda_file": sub.eda_file or "",
            "netlist_file": sub.netlist_file or "", "program_file": sub.program_file or "",
            "description": sub.description or "", "software": sub.software or "",
            "links": sub.links or "", "score": sub.ai_score,
            "feedback": json.loads(sub.ai_feedback or "{}") if sub.ai_feedback else None,
            "status": sub.status, "created_at": str(sub.created_at)[:16]}


@router.get("/lab-tasks")
def lab_tasks(category: str = "", db: Session = Depends(get_db)):
    q = select(LabTask).order_by(LabTask.id)
    if category:
        q = q.where(LabTask.category == category)
    rows = db.scalars(q).all()
    return {"items": [_lab_row(t) for t in rows]}


@router.get("/lab-tasks/{tid}")
def lab_task_detail(tid: int, db: Session = Depends(get_db)):
    t = db.get(LabTask, tid)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "实验任务不存在")
    return _lab_row(t)


def _lab_row(t: LabTask) -> dict:
    return {"id": t.id, "category": t.category, "title": t.title,
            "description": t.description or "",
            "requirements": json.loads(t.requirements_json or "[]"),
            "checkpoints": json.loads(t.checkpoints_json or "[]"),
            "formats": t.formats or "",
            "recording_required": bool(t.recording_required)}


def _ext(url: str) -> str:
    name = (url or "").split("?")[0].rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def _analyze_lab(sub: HardwareSubmission, task: LabTask) -> dict:
    reqs = json.loads(task.requirements_json or "[]")
    checkpoints = json.loads(task.checkpoints_json or "[]")
    cp_urls = json.loads(sub.checkpoints_json or "[]")
    urls = [sub.circuit_image, sub.eda_file, sub.netlist_file,
            sub.program_file, sub.recording] + cp_urls
    exts = {_ext(u) for u in urls if u}
    desc = (sub.description or "").lower()

    results = []
    earned = total = 0
    for req in reqs:
        chk = req.get("check", {})
        typ = chk.get("type")
        met, evidence = False, ""
        if typ == "file":
            want = [x.lower().lstrip(".") for x in chk.get("ext", [])]
            hit = [e for e in exts if e in want]
            met = bool(hit)
            evidence = ("已上传：" + "、".join("." + h for h in hit)) if met else "缺少 " + "/".join("." + w for w in want)
        elif typ == "checkpoint":
            idx = int(chk.get("index", 0))
            label = checkpoints[idx] if idx < len(checkpoints) else f"节点 {idx + 1}"
            met = bool(cp_urls[idx]) if idx < len(cp_urls) else False
            evidence = ("已上传截图：" + label) if met else ("缺少截图：" + label)
        elif typ == "text":
            kws = [k.lower() for k in chk.get("keywords", [])]
            hit = [k for k in kws if k in desc]
            met = bool(kws) and len(hit) == len(kws)
            evidence = ("说明命中：" + "、".join(hit)) if met else ("说明缺少：" + "、".join(k for k in kws if k not in hit))
        elif typ == "recording":
            if sub.mode != "interview":
                results.append({"label": req["label"], "points": req["points"],
                                "met": None, "evidence": "练习模式不要求录屏"})
                continue
            met = bool(sub.recording)
            evidence = "已上传录屏" if met else "面试要求录屏，尚未上传"
        else:
            evidence = "未识别的检查类型"
        total += req["points"]
        if met:
            earned += req["points"]
        results.append({"label": req["label"], "points": req["points"],
                        "met": met, "evidence": evidence})

    score = round(100 * earned / total) if total else 0
    decision = "达标" if score >= 80 else "部分达标" if score >= 60 else "未达标"
    return {"score": score, "decision": decision, "mode": sub.mode,
            "task": task.title, "requirements": results,
            "checkpoints": checkpoints,
            "summary": f"按任务需求 {len([r for r in results if r['met'] is not None])} 项评分，{decision}（{score} 分）",
            "feedback": [f"{r['label']}：{'✓' if r['met'] else '✗' if r['met'] is False else '—'} {r['evidence']}" for r in results]}


@router.post("/submissions", status_code=201)
def create_submission(body: SubmitIn, user: User = Depends(current_user),
                      db: Session = Depends(get_db)):
    if body.job_id is not None and not db.get(Job, body.job_id):
        body.job_id = None
    sub = HardwareSubmission(user_id=user.id, title=body.title.strip() or "硬件与代码提交",
                             category=body.category or "hardware",
                             lab_task_id=body.lab_task_id,
                             checkpoints_json=json.dumps(body.checkpoints or [], ensure_ascii=False),
                             mode=body.mode or "practice",
                             job_id=body.job_id, task_id=body.task_id,
                             project_id=body.project_id, recording=body.recording or None, circuit_image=body.circuit_image or None,
                             eda_file=body.eda_file or None, netlist_file=body.netlist_file or None,
                             program_file=body.program_file or None,
                             description=body.description or None,
                             software=body.software or None,
                             links=body.links or None, status="submitted")
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return _row(sub)


@router.get("/submissions/mine")
def my_submissions(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(HardwareSubmission)
                      .where(HardwareSubmission.user_id == user.id)
                      .order_by(HardwareSubmission.id.desc())).all()
    return {"items": [_row(x) for x in rows]}


@router.post("/submissions/{sid}/ai-check")
def ai_check(sid: int, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    sub = db.get(HardwareSubmission, sid)
    if not sub or sub.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "提交不存在")
    task = db.get(LabTask, sub.lab_task_id) if sub.lab_task_id else None
    result = _analyze_lab(sub, task) if task else _analyze(sub, db)
    sub.ai_score = result["score"]
    sub.ai_feedback = json.dumps(result, ensure_ascii=False)
    sub.status = "checked"
    db.commit()
    return _row(sub)


@router.get("/all")
def all_submissions(user: User = Depends(require_roles("teacher", "admin", "hr")),
                    db: Session = Depends(get_db)):
    rows = db.execute(select(HardwareSubmission, User)
                      .join(User, User.id == HardwareSubmission.user_id)
                      .order_by(HardwareSubmission.id.desc())).all()
    return {"items": [{**_row(s), "candidate": u.real_name, "school": u.school}
                      for s, u in rows]}
