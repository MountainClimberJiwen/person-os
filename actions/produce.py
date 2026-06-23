# actions/produce.py
"""内容生产相关 Action。"""
from datetime import datetime
from typing import Optional, List

from config import get_db, get_kimi_client, KIMI_MODEL, logger
from ontology.models import Content, Product, Audience, Insight
from ontology.links import content_insight_link, content_audience_link, product_insight_link, product_audience_link
from functions.content import embed_text


def _call_kimi(prompt: str, max_tokens: int = 400) -> str:
    """通用 Kimi 调用。"""
    try:
        client = get_kimi_client()
        resp = client.chat.completions.create(
            model=KIMI_MODEL,
            max_tokens=max_tokens,
            temperature=0.7,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content.strip()
    except Exception as exc:
        logger.warning("Kimi 调用失败：%s", exc)
        return ""


def create_content(
    title: str,
    format: str,
    platform: str,
    insight_ids: List[str],
    audience_ids: Optional[List[str]] = None,
    body: Optional[str] = None,
) -> dict:
    """
    基于 Insight 创建内容草稿。
    如果未提供 body，自动调用 Kimi 生成。
    """
    db = get_db()
    try:
        insights = [db.get(Insight, iid) for iid in insight_ids]
        insights = [i for i in insights if i]
        if not insights:
            return {"error": "至少需要一条有效 Insight"}

        audiences = []
        if audience_ids:
            audiences = [db.get(Audience, aid) for aid in audience_ids]
            audiences = [a for a in audiences if a]

        insight_text = "\n".join(f"- {i.statement}" for i in insights)
        audience_text = "\n".join(
            f"- {a.segment}，痛点：{a.pain_points}" for a in audiences
        )

        if not body:
            prompt = (
                f"请基于以下洞察为 {platform} 写一篇 {format} 草稿。\n\n"
                f"标题：{title}\n\n"
                f"核心洞察：\n{insight_text}\n\n"
                f"目标受众：\n{audience_text}\n\n"
                "请直接输出正文内容，不要加总结表格。"
            )
            body = _call_kimi(prompt, max_tokens=1200)

        content = Content(
            title=title,
            format=format,
            platform=platform,
            body=body or "",
            status="draft",
            embedding=embed_text(title + " " + (body or "")),
        )
        db.add(content)
        db.commit()

        for iid in insight_ids:
            db.execute(
                content_insight_link.insert().values(
                    content_id=content.id, insight_id=iid
                )
            )
        for aid in (audience_ids or []):
            db.execute(
                content_audience_link.insert().values(
                    content_id=content.id, audience_id=aid
                )
            )
        db.commit()

        return {
            "content_id": content.id,
            "title": title,
            "format": format,
            "platform": platform,
            "status": content.status,
        }
    except Exception as exc:
        db.rollback()
        logger.exception("create_content 失败")
        raise
    finally:
        db.close()


def create_product(
    name: str,
    type: str,
    description: str,
    insight_ids: Optional[List[str]] = None,
    audience_ids: Optional[List[str]] = None,
    revenue_model: Optional[str] = None,
) -> dict:
    """基于 Insight 创建产品构想。"""
    db = get_db()
    try:
        product = Product(
            name=name,
            type=type,
            description=description,
            status="idea",
            revenue_model=revenue_model,
        )
        db.add(product)
        db.commit()

        for iid in (insight_ids or []):
            db.execute(
                product_insight_link.insert().values(
                    product_id=product.id, insight_id=iid
                )
            )
        for aid in (audience_ids or []):
            db.execute(
                product_audience_link.insert().values(
                    product_id=product.id, audience_id=aid
                )
            )
        db.commit()

        return {
            "product_id": product.id,
            "name": name,
            "type": type,
            "status": product.status,
        }
    except Exception as exc:
        db.rollback()
        logger.exception("create_product 失败")
        raise
    finally:
        db.close()
