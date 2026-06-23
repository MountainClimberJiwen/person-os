# config.py
import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 加载 .env
load_dotenv(Path(__file__).parent / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./person_os.db")
MOONSHOT_API_KEY = os.getenv("MOONSHOT_API_KEY")
KIMI_MODEL = os.getenv("KIMI_MODEL", "moonshot-v1-8k")
KIMI_EMBEDDING_MODEL = os.getenv("KIMI_EMBEDDING_MODEL", "moonshot-v1-embedding")
KIMI_BASE_URL = os.getenv("KIMI_BASE_URL", "https://api.moonshot.cn/v1")

# 日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("personos")

# 数据库
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

# Kimi 客户端（OpenAI-compatible）
_kclient = None


def get_kimi_client():
    """返回 Kimi (Moonshot) OpenAI 兼容客户端。"""
    global _kclient
    if _kclient is None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ImportError("请安装 openai: pip install openai") from exc

        if not MOONSHOT_API_KEY:
            raise RuntimeError(
                "未设置 MOONSHOT_API_KEY，请在 .env 中配置或使用虚拟模式。"
            )
        _kclient = OpenAI(
            api_key=MOONSHOT_API_KEY,
            base_url=KIMI_BASE_URL,
        )
    return _kclient


def get_db():
    """返回一个新的数据库 Session。"""
    return SessionLocal()


def init_db():
    """初始化所有表。"""
    from ontology.models import Base
    from ontology.links import (
        signal_source_link,
        thought_signal_link,
        signal_insight_link,
        thought_insight_link,
        insight_concept_link,
        content_insight_link,
        content_audience_link,
        product_insight_link,
        product_audience_link,
        thought_thought_link,
    )

    Base.metadata.create_all(bind=engine)
    logger.info("数据库表初始化完成")
