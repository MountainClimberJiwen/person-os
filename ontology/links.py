# ontology/links.py
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Table, ForeignKey

from ontology.models import Base


# ─── LinkTypes（关联表）────────────────────────────────


signal_source_link = Table(
    "link_signal_source",
    Base.metadata,
    Column("signal_id", String, ForeignKey("signals.id"), primary_key=True),
    Column("source_id", String, ForeignKey("sources.id"), primary_key=True),
)


thought_signal_link = Table(
    "link_thought_signal",
    Base.metadata,
    Column("thought_id", String, ForeignKey("thoughts.id"), primary_key=True),
    Column("signal_id", String, ForeignKey("signals.id"), primary_key=True),
    Column("relation", String, default="triggered_by"),  # triggered_by / challenges / supports
    Column("created_at", DateTime, default=datetime.utcnow),
)


signal_insight_link = Table(
    "link_signal_insight",
    Base.metadata,
    Column("signal_id", String, ForeignKey("signals.id"), primary_key=True),
    Column("insight_id", String, ForeignKey("insights.id"), primary_key=True),
)


thought_insight_link = Table(
    "link_thought_insight",
    Base.metadata,
    Column("thought_id", String, ForeignKey("thoughts.id"), primary_key=True),
    Column("insight_id", String, ForeignKey("insights.id"), primary_key=True),
)


insight_concept_link = Table(
    "link_insight_concept",
    Base.metadata,
    Column("insight_id", String, ForeignKey("insights.id"), primary_key=True),
    Column("concept_id", String, ForeignKey("concepts.id"), primary_key=True),
)


content_insight_link = Table(
    "link_content_insight",
    Base.metadata,
    Column("content_id", String, ForeignKey("contents.id"), primary_key=True),
    Column("insight_id", String, ForeignKey("insights.id"), primary_key=True),
)


content_audience_link = Table(
    "link_content_audience",
    Base.metadata,
    Column("content_id", String, ForeignKey("contents.id"), primary_key=True),
    Column("audience_id", String, ForeignKey("audiences.id"), primary_key=True),
)


product_insight_link = Table(
    "link_product_insight",
    Base.metadata,
    Column("product_id", String, ForeignKey("products.id"), primary_key=True),
    Column("insight_id", String, ForeignKey("insights.id"), primary_key=True),
)


product_audience_link = Table(
    "link_product_audience",
    Base.metadata,
    Column("product_id", String, ForeignKey("products.id"), primary_key=True),
    Column("audience_id", String, ForeignKey("audiences.id"), primary_key=True),
)


thought_thought_link = Table(
    "link_thought_thought",
    Base.metadata,
    Column("from_thought_id", String, ForeignKey("thoughts.id"), primary_key=True),
    Column("to_thought_id", String, ForeignKey("thoughts.id"), primary_key=True),
    Column("relation", String, default="leads_to"),  # leads_to / contradicts / supports
)
