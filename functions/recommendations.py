# functions/recommendations.py
"""
基于 Insight 推荐最合适的输出行动。
把“这个洞察可以用来做什么”自动化。
"""
import json
from typing import Optional

from config import get_db, get_kimi_client, KIMI_MODEL, logger
from ontology.models import Insight, Thought, Signal, Audience, Concept, Content, Product
from ontology.links import (
    signal_insight_link,
    thought_insight_link,
    insight_concept_link,
)
from functions.scoring import cosine_similarity
from functions.content import embed_text


def _fetch_linked_evidence(db, insight_id: str) -> tuple[list[str], list[str]]:
    """获取与 Insight 关联的 Signal 和 Thought 内容。"""
    signal_ids = [
        r[0] for r in db.execute(
            signal_insight_link.select().where(
                signal_insight_link.c.insight_id == insight_id
            )
        )
    ]
    thought_ids = [
        r[0] for r in db.execute(
            thought_insight_link.select().where(
                thought_insight_link.c.insight_id == insight_id
            )
        )
    ]

    signals = db.query(Signal).filter(Signal.id.in_(signal_ids)).all() if signal_ids else []
    thoughts = db.query(Thought).filter(Thought.id.in_(thought_ids)).all() if thought_ids else []

    signal_texts = [s.content for s in signals]
    thought_texts = [t.content for t in thoughts]
    return signal_texts, thought_texts


def _find_best_audience(db, insight: Insight) -> Optional[Audience]:
    """基于 embedding 找出最匹配的受众。"""
    if not insight.embedding:
        return None
    audiences = db.query(Audience).all()
    best = None
    best_score = 0.0
    for audience in audiences:
        text = f"{audience.segment} {audience.pain_points} {audience.desired_outcomes}"
        emb = embed_text(text)
        score = cosine_similarity(insight.embedding, emb)
        if score > best_score:
            best_score = score
            best = audience
    return best if best_score > 0.5 else None


def _call_kimi_for_action(insight: Insight, signal_texts: list, thought_texts: list,
                          audiences: list, concepts: list, existing_contents: list,
                          existing_products: list) -> dict:
    """调用 Kimi 生成结构化输出行动建议。"""
    try:
        client = get_kimi_client()
    except Exception as exc:
        logger.warning("Kimi 不可用，无法生成行动建议：%s", exc)
        return _fallback_recommendation(insight)

    prompt = f"""你是一位个人知识产品策略顾问。请根据以下 Insight 及其证据，推荐最合适的下一步输出行动。

要求输出严格为 JSON，不要包含其他解释文字。JSON 结构如下：
{{
  "action_type": "content|product|concept|research|wait",
  "confidence": 0.0-1.0,
  "reasoning": "50字以内的推理",
  "recommended_output": {{
    "if_content": {{
      "title": "建议标题",
      "format": "article/post/thread/video/podcast/newsletter",
      "platform": "微信公众号/小红书/Twitter/YouTube/Newsletter/播客",
      "angle": "切入角度"
    }},
    "if_product": {{
      "name": "产品名",
      "type": "app/course/template/tool/consult",
      "pitch": "一句话卖点"
    }}
  }},
  "target_audience": "最匹配的受众描述",
  "next_steps": ["步骤1", "步骤2", "步骤3"]
}}

Insight: {insight.statement}
置信度: {insight.confidence}
展开说明: {insight.elaboration or '无'}

支撑证据：
- 外部信号：
{chr(10).join(f"  • {t[:150]}" for t in signal_texts) or "  （无）"}
- 个人想法：
{chr(10).join(f"  • {t[:150]}" for t in thought_texts) or "  （无）"}

可选受众：
{chr(10).join(f"  • {a.segment}，痛点：{a.pain_points}" for a in audiences) or "  （无）"}

相关概念：
{chr(10).join(f"  • {c.name}" for c in concepts) or "  （无）"}

已有内容：
{chr(10).join(f"  • {c.title}" for c in existing_contents) or "  （无）"}

已有产品：
{chr(10).join(f"  • {p.name}" for p in existing_products) or "  （无）"}
"""

    try:
        resp = client.chat.completions.create(
            model=KIMI_MODEL,
            max_tokens=800,
            temperature=0.5,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = resp.choices[0].message.content.strip()
        # 去掉可能的 markdown 代码块
        if raw.startswith("```json"):
            raw = raw[7:]
        if raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()
        return json.loads(raw)
    except Exception as exc:
        logger.warning("Kimi 行动建议解析失败：%s", exc)
        return _fallback_recommendation(insight)


def _fallback_recommendation(insight: Insight) -> dict:
    """Kimi 不可用时基于规则的兜底建议。"""
    confidence = insight.confidence or 0.5
    if confidence >= 0.7:
        action = "content"
        reasoning = "洞察置信度较高，建议先输出内容验证市场反馈"
    elif confidence >= 0.5:
        action = "concept"
        reasoning = "洞察初具雏形，建议先沉淀为概念并补充证据"
    else:
        action = "research"
        reasoning = "洞察置信度不足，建议继续收集信号和想法"

    return {
        "action_type": action,
        "confidence": confidence,
        "reasoning": reasoning,
        "recommended_output": {
            "if_content": {
                "title": insight.statement[:30],
                "format": "article",
                "platform": "微信公众号",
                "angle": "从第一性原理解释该观点",
            },
            "if_product": {
                "name": "",
                "type": "",
                "pitch": "",
            },
        },
        "target_audience": "待补充",
        "next_steps": [
            "补充更多 Signal 或 Thought 作为证据",
            "明确目标受众的痛点",
            "根据建议格式撰写初稿",
        ],
        "fallback": True,
    }


def recommend_output_action(insight_id: str) -> dict:
    """
    基于 Insight 推荐最合适的输出行动。
    返回结构化建议，包括 action_type、输出形式、目标受众、下一步。
    """
    db = get_db()
    try:
        insight = db.get(Insight, insight_id)
        if not insight:
            return {"error": "Insight 不存在"}

        signal_texts, thought_texts = _fetch_linked_evidence(db, insight_id)

        # 相关概念
        concept_ids = [
            r[0] for r in db.execute(
                insight_concept_link.select().where(
                    insight_concept_link.c.insight_id == insight_id
                )
            )
        ]
        concepts = db.query(Concept).filter(Concept.id.in_(concept_ids)).all() if concept_ids else []

        # 所有受众
        audiences = db.query(Audience).all()

        # 已有内容和产品
        existing_contents = db.query(Content).all()
        existing_products = db.query(Product).all()

        recommendation = _call_kimi_for_action(
            insight, signal_texts, thought_texts,
            audiences, concepts, existing_contents, existing_products,
        )

        # 补充最佳匹配受众
        best_audience = _find_best_audience(db, insight)
        if best_audience:
            recommendation["best_audience_match"] = {
                "audience_id": best_audience.id,
                "segment": best_audience.segment,
                "pain_points": best_audience.pain_points,
            }

        recommendation["insight_id"] = insight_id
        recommendation["insight_statement"] = insight.statement
        return recommendation
    finally:
        db.close()
