
import os
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

MONGODB_URI = os.getenv("MONGODB_URI", "")
DATABASE_NAME = os.getenv("MONGODB_DATABASE", "sample_mflix_Koldo")

# Only film-related collections are exposed to the language model.
QUERY_COLLECTIONS = {
    "movies",
    "comments",
    "theaters",
    "embedded_movies"
}

WRITE_COLLECTION = "comments"

ALLOWED_STAGES = {
    "$match",
    "$project",
    "$sort",
    "$limit",
    "$skip",
    "$unwind",
    "$group",
    "$count",
    "$lookup",
    "$addFields",
    "$set",
    "$unset",
    "$sample",
}

FORBIDDEN_KEYS = {
    "$out",
    "$merge",
    "$where",
    "$function",
    "$accumulator",
    "$unionWith",
    "$documents",
}
