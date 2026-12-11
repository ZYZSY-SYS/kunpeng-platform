"""课程素材上传：教师上传视频/PPT/PDF。"""
from __future__ import annotations

import pathlib
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from ..models.models import User
from .deps import current_user

router = APIRouter(prefix="/api/uploads", tags=["素材上传"])

UPLOAD_DIR = pathlib.Path(__file__).resolve().parents[2] / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED = {
    ".mp4": "video", ".webm": "video", ".mov": "video", ".mkv": "video",
    ".ppt": "slide", ".pptx": "slide", ".pdf": "doc",
    ".doc": "doc", ".docx": "doc", ".zip": "file",
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image", ".webp": "image",
    ".c": "code", ".h": "code", ".net": "netlist", ".cir": "netlist", ".sp": "netlist",
    ".sch": "eda", ".kicad_sch": "eda", ".kicad_pcb": "eda", ".brd": "eda", ".dsn": "eda",
    ".rar": "archive", ".7z": "archive", ".tar": "archive", ".gz": "archive",
    # 计组 / 硬件 EDA
    ".circ": "eda", ".v": "hdl", ".sv": "hdl", ".vhd": "hdl", ".vhdl": "hdl",
    ".kicad_sch": "eda", ".kicad_pcb": "eda", ".kicad_pro": "eda", ".kicad_sym": "eda",
    ".schdoc": "eda", ".pcbdoc": "eda", ".epro": "eda", ".elibz": "eda",
    ".gbr": "gerber", ".step": "mech", ".stp": "mech", ".stl": "mech",
    ".xpr": "fpga", ".bit": "fpga", ".hex": "firmware",
    # 网络
    ".pkt": "network", ".pka": "network", ".topo": "network",
    ".gns3project": "network", ".pcap": "capture", ".pcapng": "capture",
}
MAX_MB = 300


@router.post("")
async def upload(file: UploadFile, user: User = Depends(current_user)):
    ext = pathlib.Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "不支持的文件类型（支持视频/文档/图片/zip/EDA/网表/源码）")
    name = f"{uuid.uuid4().hex}{ext}"
    dest = UPLOAD_DIR / name
    size = 0
    with dest.open("wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_MB * 1024 * 1024:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                                    f"文件不能超过 {MAX_MB}MB")
            out.write(chunk)
    return {"url": f"/uploads/{name}", "name": file.filename,
            "kind": ALLOWED[ext], "size": size}
