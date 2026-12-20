"""
学习报告历史 API 路由
"""
from typing import Optional

from fastapi import APIRouter, Query

from services.report_history_service import get_report_history_service

router = APIRouter(prefix="/api/reports", tags=["Reports"])

report_history_service = get_report_history_service()


@router.get("/history")
def get_report_history(
    module: Optional[str] = Query(None, description="模块过滤: word_palace/word_vocabulary_skills/initial_cloze/word_matching/map_language_arts"),
    days: int = Query(30, ge=1, le=365, description="查询最近多少天"),
    preview: bool = Query(False, description="仅返回英语报告页显示的 12 天汇总和最近 30 份报告"),
):
    """获取本地每日报告历史"""
    history = report_history_service.get_history(module=module, days=days)
    if preview:
        # Aggregate all sessions first so even the last visible day is complete.
        return {"daily": history["daily"][:12], "reports": history["reports"][:30]}
    return history
