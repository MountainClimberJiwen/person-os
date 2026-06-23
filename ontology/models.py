# ontology/models.py
import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, Integer, DateTime, Text, JSON
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def gen_id() -> str:
    return str(uuid.uuid4())


# ─── Enums ───────────────────────────────────────────


class TrustLevel(str, enum.Enum):
    high = "high"
    medium = "medium"
    low = "low"


class SignalStatus(str, enum.Enum):
    raw = "raw"
    processed = "processed"
    archived = "archived"


class ThoughtType(str, enum.Enum):
    observation = "observation"    # 我注意到...
    question = "question"          # 我想知道...
    hypothesis = "hypothesis"      # 我猜测...
    disagreement = "disagreement"  # 我不认同...
    connection = "connection"      # 这让我想到...
    vision = "vision"              # 如果...会怎样


class ThoughtMaturity(str, enum.Enum):
    fleeting = "fleeting"          # 刚捕捉
    examined = "examined"          # 想了一会儿
    developed = "developed"        # 有论点有例子
    crystallized = "crystallized"  # 可以清晰表达


class ConceptMaturity(str, enum.Enum):
    fuzzy = "fuzzy"                # 模糊
    clear = "clear"                # 清晰
    teachable = "teachable"        # 可教授


class ContentFormat(str, enum.Enum):
    article = "article"
    video = "video"
    podcast = "podcast"
    post = "post"
    thread = "thread"
    newsletter = "newsletter"


class ContentStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    archived = "archived"


class ProductType(str, enum.Enum):
    app = "app"
    course = "course"
    template = "template"
    tool = "tool"
    consult = "consult"


# ─── ObjectTypes ─────────────────────────────────────


class Source(Base):
    """信息源"""
    __tablename__ = "sources"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    url = Column(String)
    type = Column(String)  # RSS/Newsletter/Twitter/YouTube/Podcast/manual
    trust_level = Column(String, default=TrustLevel.medium)
    domain_tags = Column(JSON, default=list)  # ["AI", "产品", "商业"]
    last_fetched = Column(DateTime)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


class Signal(Base):
    """外部信息片段"""
    __tablename__ = "signals"

    id = Column(String, primary_key=True, default=gen_id)
    title = Column(String)
    content = Column(Text, nullable=False)
    url = Column(String)
    source_id = Column(String)  # FK → Source
    score = Column(Float, default=0.0)
    status = Column(String, default=SignalStatus.raw)
    tags = Column(JSON, default=list)
    captured_at = Column(DateTime, default=datetime.utcnow)
    embedding = Column(JSON)  # list[float]


class Thought(Base):
    """个人想法"""
    __tablename__ = "thoughts"

    id = Column(String, primary_key=True, default=gen_id)
    content = Column(Text, nullable=False)  # 原始文字
    trigger = Column(String)                 # 触发源
    type = Column(String, default=ThoughtType.observation)
    energy = Column(Integer, default=5)      # 1-10
    maturity = Column(String, default=ThoughtMaturity.fleeting)
    captured_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    embedding = Column(JSON)


class Insight(Base):
    """洞察——想法+信号碰撞的产物"""
    __tablename__ = "insights"

    id = Column(String, primary_key=True, default=gen_id)
    statement = Column(Text, nullable=False)  # 一句话核心观点
    elaboration = Column(Text)                # 展开说明
    confidence = Column(Float, default=0.5)   # 0-1
    decay_rate = Column(String, default="slow")  # slow/medium/fast
    formed_at = Column(DateTime, default=datetime.utcnow)
    last_reviewed = Column(DateTime)
    embedding = Column(JSON)


class Concept(Base):
    """概念——长期积累的知识单元"""
    __tablename__ = "concepts"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False, unique=True)
    definition = Column(Text)
    my_understanding = Column(Text)           # 用自己的话说
    maturity = Column(String, default=ConceptMaturity.fuzzy)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class Content(Base):
    """内容作品"""
    __tablename__ = "contents"

    id = Column(String, primary_key=True, default=gen_id)
    title = Column(String, nullable=False)
    format = Column(String)
    platform = Column(String)
    body = Column(Text)
    status = Column(String, default=ContentStatus.draft)
    published_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    metrics = Column(JSON, default=dict)      # {"views": 0, "shares": 0}
    embedding = Column(JSON)


class Product(Base):
    """产品"""
    __tablename__ = "products"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    type = Column(String)
    description = Column(Text)
    status = Column(String, default="idea")  # idea/building/launched
    revenue_model = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class Audience(Base):
    """受众细分"""
    __tablename__ = "audiences"

    id = Column(String, primary_key=True, default=gen_id)
    segment = Column(String, nullable=False)  # "独立开发者 25-35岁"
    pain_points = Column(JSON, default=list)
    desired_outcomes = Column(JSON, default=list)
    platforms = Column(JSON, default=list)
    estimated_size = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class DecisionLog(Base):
    """决策日志——个人版 Decision Lineage"""
    __tablename__ = "decision_logs"

    id = Column(String, primary_key=True, default=gen_id)
    decision = Column(Text, nullable=False)
    context = Column(Text)
    tradeoffs = Column(Text)
    related_goal = Column(String)
    energy_at_time = Column(Integer)
    review_due_at = Column(DateTime)  # 3个月后复盘
    outcome = Column(Text)            # 复盘时填写
    created_at = Column(DateTime, default=datetime.utcnow)
