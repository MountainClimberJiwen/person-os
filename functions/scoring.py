# functions/scoring.py
"""
Signal 评分与向量相似度工具。
为简化部署，这里直接用 SQLite 中存储的 embedding 做 Python 计算，
不强制依赖 ChromaDB。
"""
import math
from datetime import datetime, timedelta
from typing import Optional

from config import get_db, logger
from ontology.models import Signal, Source, Insight


def cosine_similarity(a: list, b: list) -> float:
    """计算两个向量的余弦相似度。维度不一致时返回 0 并警告。"""
    if not a or not b:
        return 0.0
    if len(a) != len(b):
        logger.warning("embedding 维度不一致：%s vs %s", len(a), len(b))
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x ** 2 for x in a))
    mag_b = math.sqrt(sum(x ** 2 for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def _find_top_similar(
    query_embedding: list,
    candidates: list,
    top_n: int = 3,
    threshold: float = 0.0,
) -> list[tuple]:
    """从候选对象中找出与 query 最相似的前 N 个。"""
    scored = []
    for item in candidates:
        emb = getattr(item, "embedding", None)
        if not emb:
            continue
        sim = cosine_similarity(query_embedding, emb)
        if sim >= threshold:
            scored.append((sim, item))
    scored.sort(key=lambda x: -x[0])
    return scored[:top_n]


def score_signal(signal_id: str) -> float:
    """
    评估一条 Signal 的价值，返回 0-100 分。
    """
    db = get_db()
    try:
        signal = db.get(Signal, signal_id)
        if not signal:
            return 0.0

        source = db.get(Source, signal.source_id) if signal.source_id else None
        score = 0.0

        # 规则1：来源可信度（0-20分）
        trust_map = {"high": 20, "medium": 12, "low": 5}
        if source:
            score += trust_map.get(source.trust_level, 10)

        # 规则2：和现有 Insight 的语义相关度（0-30分）
        if signal.embedding:
            insights = db.query(Insight).all()
            top = _find_top_similar(signal.embedding, insights, top_n=3)
            if top:
                avg_similarity = sum(sim for sim, _ in top) / len(top)
                score += avg_similarity * 30

        # 规则3：和现有 Insight 的张力（挑战现有认知加分）（0-25分）
        if signal.embedding:
            insights = db.query(Insight).limit(20).all()
            for insight in insights:
                if not insight.embedding:
                    continue
                sim = cosine_similarity(signal.embedding, insight.embedding)
                # 相似度 0.3-0.6 区间 = 有张力但不是完全无关
                if 0.3 < sim < 0.6:
                    score += 5
                    break

        # 规则4：时效性（0-15分）
        captured_at = signal.captured_at or datetime.utcnow()
        age_days = (datetime.utcnow() - captured_at).days
        if age_days == 0:
            score += 15
        elif age_days <= 3:
            score += 10
        elif age_days <= 7:
            score += 5

        # 规则5：内容长度（0-10分）
        word_count = len(signal.content.split())
        if word_count > 500:
            score += 10
        elif word_count > 200:
            score += 6
        elif word_count > 50:
            score += 3

        return min(score, 100.0)
    finally:
        db.close()
