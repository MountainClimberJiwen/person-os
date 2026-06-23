# ontology/database.py
"""兼容原方案 import 路径的数据库入口。"""
from config import engine, SessionLocal, init_db

__all__ = ["engine", "SessionLocal", "init_db"]
