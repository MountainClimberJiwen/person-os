# functions/content.py
"""内容选题推荐。"""
import hashlib
import math
from typing import Optional

from config import get_db, get_kimi_client, KIMI_MODEL, KIMI_EMBEDDING_MODEL, logger
from ontology.models import Insight, Audience
from functions.scoring import cosine_similarity


def embed_text(text: str) -> list[float]:
    """
    生成文本 embedding。
    优先调用 Kimi Embedding API；未配置或调用失败时回退到占位实现。
    """
    if not text:
        text = ""

    try:
        client = get_kimi_client()
        resp = client.embeddings.create(
            model=KIMI_EMBEDDING_MODEL,
            input=text[:8000],  # 留足余量
        )
        return resp.data[0].embedding
    except Exception as exc:
        logger.debug("Kimi Embedding 不可用，回退到占位实现：%s", exc)

    # 占位实现：确定性 hash 向量
    h = int(hashlib.md5(text.encode("utf-8")).hexdigest(), 16)
    return [(math.sin(h * i) + 1) / 2 for i in range(1, 385)]


def suggest_formats(platforms: list) -> list[str]:
    """根据受众平台推荐内容格式。"""
    mapping = {
        "微信公众号": ["article"],
        "小红书": ["post"],
        "Twitter/X": ["thread"],
        "YouTube": ["video"],
        "Newsletter": ["newsletter"],
        "播客": ["podcast"],
    }
    formats = []
    for p in platforms or []:
        formats.extend(mapping.get(p, []))
    return list(set(formats)) or ["article"]


def _call_kimi_for_angle(insight: Insight, audience: Audience) -> str:
    """调用 Kimi 生成一句话内容角度建议。"""
    try:
        client = get_kimi_client()
        resp = client.chat.completions.create(
            model=KIMI_MODEL,
            max_tokens=100,
            temperature=0.7,
            messages=[{
                "role": "user",
                "content": (
                    f"洞察：{insight.statement}\n"
                    f"受众：{audience.segment}\n"
                    f"受众痛点：{audience.pain_points}\n"
                    "请用一句话给出内容角度建议，不超过30字。"
                ),
            }],
        )
        return resp.choices[0].message.content.strip()
    except Exception as exc:
        logger.warning("Kimi 生成角度建议失败：%s", exc)
        return "角度建议待补充"


def recommend_content_ideas(audience_id: Optional[str] = None) -> list[dict]:
    """基于成熟 Insight 和受众痛点推荐内容选题。"""
    db = get_db()
    try:
        mature_insights = db.query(Insight).filter(Insight.confidence >= 0.65).all()
        audiences = (
            [db.get(Audience, audience_id)] if audience_id
            else db.query(Audience).all()
        )

        ideas = []
        for insight in mature_insights:
            if not insight.embedding:
                continue
            for audience in audiences:
                if not audience:
                    continue
                pain_text = str(audience.pain_points or [])
                pain_embedding = embed_text(pain_text)
                fit = cosine_similarity(insight.embedding, pain_embedding)

                if fit > 0.5:
                    ideas.append({
                        "insight_id": insight.id,
                        "insight": insight.statement[:100],
                        "audience_id": audience.id,
                        "audience": audience.segment,
                        "pain_fit": round(fit, 2),
                        "suggested_formats": suggest_formats(audience.platforms),
                        "angle_hint": _call_kimi_for_angle(insight, audience),
                    })

        return sorted(ideas, key=lambda x: -x["pain_fit"])[:10]
    finally:
        db.close()
