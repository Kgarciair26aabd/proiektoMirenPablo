
from datetime import datetime, timezone
from typing import Any

import streamlit as st
from bson import json_util
from pymongo import MongoClient, DESCENDING

from config import DATABASE_NAME, MODEL


@st.cache_resource(show_spinner=False)
def get_mongo_client(uri: str) -> MongoClient:
    return MongoClient(uri, serverSelectionTimeoutMS=7000)


def ensure_log_indexes(db) -> None:
    db.assistant_logs.create_index(
        [("created_at", DESCENDING)],
        name="idx_assistant_logs_created_at",
    )
    db.assistant_logs.create_index(
        "status",
        name="idx_assistant_logs_status",
    )


def start_log(db, user_request: str) -> ObjectId:
    result = db.assistant_logs.insert_one({
        "user_request": user_request,
        "database": DATABASE_NAME,
        "ai_provider": "ollama",
        "ai_model": MODEL,
        "created_at": datetime.now(timezone.utc),
        "status": "processing",
        "generated_aggregation": [],
    })
    return result.inserted_id


def update_log(db, log_id: ObjectId, values: dict[str, Any]) -> None:
    db.assistant_logs.update_one(
        {"_id": log_id},
        {"$set": values},
    )
