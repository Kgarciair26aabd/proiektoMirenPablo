
from typing import Literal

from pydantic import BaseModel, ConfigDict


class MongoPlan(BaseModel):
    """The model returns a plan, never executable Python or JavaScript."""

    model_config = ConfigDict(extra="forbid")

    action: Literal[
        "query",
        "insert_comment",
        "update_comment",
        "delete_comment",
        "clarify",
    ]

    collection: Literal[
        "movies",
        "comments",
        "theaters",
        "embedded_movies",
    ]

    description: str
    pipeline_json: str
    movie_title: str
    author_name: str
    author_email: str
    comment_text: str
    comment_id: str
    new_text: str
    clarification_question: str
