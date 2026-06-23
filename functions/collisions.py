# functions/collisions.py
"""
核心 Function：找到 Thought 和 Signal 之间的碰撞点。
碰撞 = 原创洞察最可能产生的地方。
"""
from collections import Counter

from config import get_db
from ontology.models import Thought, Signal, ThoughtMaturity
from functions.scoring import cosine_similarity


def find_collisions(min_thought_energy: int = 5) -> list[dict]:
    """
    找出 Thought 和 Signal 之间的语义碰撞。
    返回按 priority 排序的碰撞列表。
    """
    db = get_db()
    try:
        thoughts = (
            db.query(Thought)
            .filter(
                Thought.maturity != ThoughtMaturity.fleeting,
                Thought.energy >= min_thought_energy,
                Thought.embedding.isnot(None),
            )
            .all()
        )

        signals = (
            db.query(Signal)
            .filter(
                Signal.status == "processed",
                Signal.score >= 40,
                Signal.embedding.isnot(None),
            )
            .all()
        )

        collisions = []
        for thought in thoughts:
            for signal in signals:
                similarity = cosine_similarity(thought.embedding, signal.embedding)

                if similarity > 0.75:
                    collisions.append({
                        "type": "reinforcement",
                        "thought_id": thought.id,
                        "thought": thought.content[:100],
                        "signal_id": signal.id,
                        "signal": signal.title or signal.content[:60],
                        "similarity": round(similarity, 3),
                        "action_hint": "你的想法有外部证据支撑，可以写一篇有数据的观点文章",
                        "priority": thought.energy * similarity,
                    })
                elif 0.3 < similarity < 0.6:
                    collisions.append({
                        "type": "tension",
                        "thought_id": thought.id,
                        "thought": thought.content[:100],
                        "signal_id": signal.id,
                        "signal": signal.title or signal.content[:60],
                        "similarity": round(similarity, 3),
                        "action_hint": "你的想法和外部信息有张力，这里有一篇反直觉文章",
                        "priority": thought.energy * (1 - similarity) * 1.5,  # 张力更有价值
                    })

        return sorted(collisions, key=lambda x: -x["priority"])[:20]
    finally:
        db.close()


def find_thinking_patterns() -> dict:
    """识别个人思维模式。"""
    db = get_db()
    try:
        thoughts = db.query(Thought).all()
        if not thoughts:
            return {
                "total_thoughts": 0,
                "dominant_type": None,
                "type_distribution": {},
                "avg_energy": 0.0,
                "fleeting_rate": 0.0,
            }

        type_counts = Counter(t.type for t in thoughts)
        avg_energy = sum(t.energy for t in thoughts) / len(thoughts)
        fleeting_rate = sum(1 for t in thoughts if t.maturity == "fleeting") / len(thoughts)

        return {
            "total_thoughts": len(thoughts),
            "dominant_type": type_counts.most_common(1)[0],
            "type_distribution": dict(type_counts),
            "avg_energy": round(avg_energy, 1),
            "fleeting_rate": round(fleeting_rate, 2),
        }
    finally:
        db.close()
