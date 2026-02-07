"""
MongoDB connection helpers.
"""
import os
from functools import lru_cache
from pymongo import MongoClient


@lru_cache(maxsize=1)
def get_mongo_client() -> MongoClient:
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise ValueError("MONGODB_URI not set in environment variables")
    return MongoClient(uri)


def get_db():
    client = get_mongo_client()
    db_name = os.getenv("MONGODB_DB", "ai_personal_assistant")
    return client[db_name]


def users_collection():
    return get_db()["users"]


def tokens_collection():
    return get_db()["tokens"]


def memory_collection():
    return get_db()["memory"]
