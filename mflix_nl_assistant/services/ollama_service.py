
import json

import ollama
from bson import json_util

from config import MODEL
from models.mongo_plan import MongoPlan
from prompts import PLANNER_INSTRUCTIONS, ANSWER_INSTRUCTIONS, language_instructions


def get_ollama_client(host: str) -> ollama.Client:
    return ollama.Client(host=host)


def generate_plan(ai, user_request: str, language: str):

    system_prompt = (
        PLANNER_INSTRUCTIONS
        + "\n\n"
        + language_instructions(language)
    )

    response = ai.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_request,
            },
        ],
        format=MongoPlan.model_json_schema(),
        options={"temperature": 0},
    )

    return MongoPlan.model_validate_json(
        response["message"]["content"]
    )

def generate_grounded_answer(
    ai: ollama.Client,
    question: str,
    documents: list,
) -> str:
    if not documents:
        return "I couldn't find any matching documents in sample_mflix."

    safe_documents = documents[:25]

    documents_json = json_util.dumps(
    safe_documents,
    ensure_ascii=False,
)
    system_prompt = (
        ANSWER_INSTRUCTIONS
        + "\n\n"
        + language_instructions(language)
    )

    documents_json = documents_json[:26000]

    response = ai.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": (
                    f"Question: {question}\n\n"
                    f"MongoDB documents:\n{documents_json}"
                ),
            },
        ],
        options={"temperature": 0.2},
    )

    answer = response["message"]["content"].strip()

    if not answer:
        return "I couldn't generate an answer from the database results."

    return answer
