"""All MongoDB access: call documents and the agents' decision log."""
from datetime import datetime, timezone
from functools import lru_cache

from pymongo import MongoClient

from . import config


@lru_cache(maxsize=1)
def db():
    return MongoClient(config.MONGO_URL, serverSelectionTimeoutMS=5000)[config.MONGO_DB]


def reset() -> None:
    db().calls.drop()
    db().decision_logs.drop()
    db().decision_logs.create_index([("sent_to_human", 1), ("priority", 1)])


def save_call(document: dict) -> None:
    db().calls.insert_one({**document, "at": datetime.now(timezone.utc)})


def save_decision(document: dict) -> None:
    db().decision_logs.insert_one({**document, "at": datetime.now(timezone.utc)})


def human_cases() -> list[dict]:
    return list(db().decision_logs.find({"sent_to_human": True}, {"_id": 0, "at": 0}).sort([("priority", 1), ("visit_id", 1)]))
