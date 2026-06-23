# actions/review.py
"""每周复盘 Action。"""
from datetime import datetime, timedelta

from config import get_db
from ontology.models import Thought, ThoughtMaturity, Signal, Insight, Content
from functions.collisions import find_collisions, find_thinking_patterns
from functions.insights import goal_health_check, insight_ready_to_publish
from functions.content import recommend_content_ideas


def weekly_review() -> dict:
    """
    每周日触发的综合复盘（也可手动触发）。
    返回结构化的复盘报告。
    """
    db = get_db()
    try:
        week_ago = datetime.utcnow() - timedelta(days=7)

        new_signals = db.query(Signal).filter(Signal.captured_at >= week_ago).count()
        new_thoughts = db.query(Thought).filter(Thought.captured_at >= week_ago).count()
        new_insights = db.query(Insight).filter(Insight.formed_at >= week_ago).count()
        new_contents = db.query(Content).filter(Content.created_at >= week_ago).count()

        # 找本周最重要的碰撞点
        collisions = find_collisions(min_thought_energy=6)[:5]

        # 哪些 Insight 可以写了
        all_insights = db.query(Insight).all()
        ready_to_write = []
        for ins in all_insights:
            ok, reason = insight_ready_to_publish(ins.id)
            if ok:
                ready_to_write.append({
                    "insight_id": ins.id,
                    "statement": ins.statement[:80],
                })

        # 积压的 Thought（fleeting 超过 3 天）
        stale_threshold = datetime.utcnow() - timedelta(days=3)
        stale_thoughts = (
            db.query(Thought)
            .filter(
                Thought.maturity == ThoughtMaturity.fleeting,
                Thought.captured_at < stale_threshold,
            )
            .all()
        )

        # 洞察健康检查
        health_warnings = goal_health_check()

        # 内容选题推荐
        content_ideas = recommend_content_ideas()[:3]

        # 思维模式分析
        patterns = find_thinking_patterns()

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "week_summary": {
                "new_signals": new_signals,
                "new_thoughts": new_thoughts,
                "new_insights": new_insights,
                "new_contents": new_contents,
            },
            "top_collisions": collisions,
            "ready_to_write": ready_to_write,
            "stale_thoughts": [
                {"id": t.id, "content": t.content[:60]} for t in stale_thoughts
            ],
            "health_warnings": health_warnings,
            "content_ideas": content_ideas,
            "thinking_patterns": patterns,
        }
    finally:
        db.close()
