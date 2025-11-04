from __future__ import annotations

import os, uuid, shutil
from typing import Optional  # ⭐️ 关键：使用 Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.services.decision.providers.hybrid_provider import HybridOfflineProvider

router = APIRouter(tags=["decision"])

hybrid_provider = HybridOfflineProvider()
TMP_DIR = os.environ.get("DECISION_TMP_DIR", "/tmp")

def _save_upload(f: UploadFile, suffix_fallback: str) -> str:
    os.makedirs(TMP_DIR, exist_ok=True)
    suffix = os.path.splitext(f.filename or "")[1] or suffix_fallback
    path = os.path.join(TMP_DIR, f"{uuid.uuid4().hex}{suffix}")
    with open(path, "wb") as out:
        shutil.copyfileobj(f.file, out)
    return path

@router.post("/run")
async def run_decision(
    company: str = Form(...),
    source: str = Form("default"),
    research_file: Optional[UploadFile] = File(None),   # ← Optional[UploadFile]
    sentiment_file: Optional[UploadFile] = File(None),  # ← Optional[UploadFile]
    sentiment_col: Optional[str] = Form(None),          # ← Optional[str]
):
    try:
        if source == HybridOfflineProvider.slug:
            research_path = _save_upload(research_file, ".docx") if research_file else None
            sentiment_path = _save_upload(sentiment_file, ".xlsx") if sentiment_file else None
            return hybrid_provider.run(
                company=company,
                research_path=research_path,
                sentiment_path=sentiment_path,
                sentiment_col=sentiment_col,
            )
        return {"detail": "默认实现未配置，请传 source=hybrid_offline 运行离线管线"}
    except SystemExit as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"决策执行失败: {e}")


@router.get("/providers")
def list_providers():
    return {"providers": [HybridOfflineProvider.slug]}
