# actions/capture.py
"""
核心 Action：捕捉外部信息 和 捕捉个人想法。
设计原则：捕捉必须 < 3秒，处理可以延后。
"""
from datetime import datetime
from typing import Optional, List

from config import get_db, get_kimi_client, KIMI_MODEL, logger
from ontology.models import Signal, Thought, Source, Insight, Concept
from ontology.links import (
    signal_insight_link,
    thought_insight_link,
    insight_concept_link,
)
from functions.scoring import score_signal, cosine_similarity
from functions.content import embed_text


def _generate_title(content: str) -> str:
    """调用 Kimi 用 10 字以内概括内容主题。"""
    try:
        client = get_kimi_client()
        resp = client.chat.completions.create(
            model=KIMI_MODEL,
            max_tokens=50,
            temperature=0.3,
            messages=[{
                "role": "user",
                "content": f"用10字以内概括这段内容的主题：{content[:300]}",
            }],
        )
        return resp.choices[0].message.content.strip()
    except Exception as exc:
        logger.warning("Kimi 生成标题失败：%s", exc)
        return content[:30] + "..." if len(content) > 30 else content


def capture_signal(
    content: str,
    url: Optional[str] = None,
    source_name: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> dict:
    """
    捕捉外部信息片段。
    自动：评分 → 分流 → 生成 embedding。
    """
    db = get_db()
    try:
        # 找或创建 Source
        source_id = None
        if source_name:
            source = db.query(Source).filter_by(name=source_name).first()
            if not source:
                source = Source(name=source_name, type="manual")
                db.add(source)
                db.commit()
            source_id = source.id

        signal = Signal(
            content=content,
            url=url,
            source_id=source_id,
            status="raw",
            tags=tags or [],
            embedding=embed_text(content),
        )
        db.add(signal)
        db.commit()

        # 自动评分
        score = score_signal(signal.id)
        signal.score = score

        # 自动分流
        if score >= 50:
            signal.status = "processed"
            action_taken = "processed（高价值，进入待处理队列）"
        elif score >= 25:
            signal.status = "processed"
            action_taken = "processed（中等价值）"
        else:
            signal.status = "archived"
            action_taken = "archived（低价值，自动归档）"

        # 自动提取标题
        if not signal.title and len(content) > 100:
            signal.title = _generate_title(content)

        db.commit()

        return {
            "signal_id": signal.id,
            "score": score,
            "status": signal.status,
            "action_taken": action_taken,
            "title": signal.title,
        }
    except Exception as exc:
        db.rollback()
        logger.exception("capture_signal 失败")
        raise
    finally:
        db.close()


def capture_thought(
    content: str,
    trigger: Optional[str] = None,
    type: str = "observation",
    energy: int = 5,
) -> dict:
    """
    捕捉个人想法。
    设计原则：不做任何处理，原始保留，能捕捉到就是胜利。
    """
    db = get_db()
    try:
        thought = Thought(
            content=content,
            trigger=trigger,
            type=type,
            energy=energy,
            maturity="fleeting",
            embedding=embed_text(content),
        )
        db.add(thought)
        db.commit()

        return {
            "thought_id": thought.id,
            "message": "✅ 已捕捉，待处理",
            "energy": energy,
            "type": type,
        }
    except Exception as exc:
        db.rollback()
        logger.exception("capture_thought 失败")
        raise
    finally:
        db.close()


def crystallize_insight(
    statement: str,
    signal_ids: Optional[List[str]] = None,
    thought_ids: Optional[List[str]] = None,
    confidence: float = 0.6,
    concept_names: Optional[List[str]] = None,
) -> dict:
    """
    把若干 Signal + Thought 结晶成一个 Insight。
    submissionCriteria：至少 1 条证据。
    """
    db = get_db()
    try:
        total_evidence = len(signal_ids or []) + len(thought_ids or [])
        if total_evidence < 1:
            return {"error": "至少需要 1 条 Signal 或 Thought 作为证据"}

        # 检查语义重复
        embedding = embed_text(statement)
        existing = db.query(Insight).all()
        for ins in existing:
            if ins.embedding:
                sim = cosine_similarity(embedding, ins.embedding)
                if sim > 0.85:
                    return {"error": f"与已有洞察重复度过高：{ins.statement[:60]}"}

        insight = Insight(
            statement=statement,
            confidence=confidence,
            embedding=embedding,
        )
        db.add(insight)
        db.commit()

        # 建立 Links
        for sid in (signal_ids or []):
            db.execute(
                signal_insight_link.insert().values(
                    signal_id=sid, insight_id=insight.id
                )
            )

        for tid in (thought_ids or []):
            db.execute(
                thought_insight_link.insert().values(
                    thought_id=tid, insight_id=insight.id
                )
            )

        for name in (concept_names or []):
            concept = db.query(Concept).filter_by(name=name).first()
            if not concept:
                concept = Concept(name=name, maturity="fuzzy")
                db.add(concept)
                db.commit()
            db.execute(
                insight_concept_link.insert().values(
                    insight_id=insight.id, concept_id=concept.id
                )
            )

        db.commit()

        return {
            "insight_id": insight.id,
            "statement": statement,
            "evidence": total_evidence,
            "confidence": confidence,
        }
    except Exception as exc:
        db.rollback()
        logger.exception("crystallize_insight 失败")
        raise
    finally:
        db.close()
