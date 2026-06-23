# functions/insights.py
"""洞察健康检查与发布就绪判断。"""
from datetime import datetime, timedelta

from sqlalchemy import func

from config import get_db
from ontology.models import Insight, Content
from ontology.links import signal_insight_link, thought_insight_link
from functions.scoring import cosine_similarity


def insight_ready_to_publish(insight_id: str) -> tuple[bool, str]:
    """
    检查一个 Insight 是否准备好写成内容。
    返回 (是否就绪, 原因)
    """
    db = get_db()
    try:
        insight = db.get(Insight, insight_id)
        if not insight:
            return False, "Insight 不存在"

        signal_count = db.execute(
            signal_insight_link.select()
            .where(signal_insight_link.c.insight_id == insight_id)
            .with_only_columns(func.count())
        ).scalar() or 0

        thought_count = db.execute(
            thought_insight_link.select()
            .where(thought_insight_link.c.insight_id == insight_id)
            .with_only_columns(func.count())
        ).scalar() or 0

        if signal_count + thought_count < 2:
            return False, f"证据不足（当前 {signal_count + thought_count} 条，需要至少 2 条）"

        if insight.confidence < 0.6:
            return False, f"置信度不足（当前 {insight.confidence}，需要 >= 0.6）"

        contents = db.query(Content).all()
        for content in contents:
            if content.embedding and insight.embedding:
                sim = cosine_similarity(content.embedding, insight.embedding)
                if sim > 0.85:
                    return False, f"已有类似内容：{content.title}"

        return True, "✅ 可以写了"
    finally:
        db.close()


def goal_health_check() -> list[dict]:
    """检查所有重要 Insight 的新鲜度。"""
    db = get_db()
    try:
        insights = db.query(Insight).filter(Insight.confidence >= 0.7).all()
        warnings = []
        for insight in insights:
            days_since_review = (
                datetime.utcnow() - (insight.last_reviewed or insight.formed_at)
            ).days

            if insight.decay_rate == "fast" and days_since_review > 14:
                warnings.append({
                    "insight_id": insight.id,
                    "statement": insight.statement[:80],
                    "warning": f"⚠️ 快速衰减的洞察已 {days_since_review} 天未复盘",
                })
            elif insight.decay_rate == "medium" and days_since_review > 60:
                warnings.append({
                    "insight_id": insight.id,
                    "statement": insight.statement[:80],
                    "warning": f"⚠️ 该洞察已 {days_since_review} 天未复盘",
                })

        return warnings
    finally:
        db.close()
