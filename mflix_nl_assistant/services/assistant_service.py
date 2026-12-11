
from datetime import datetime, timezone
from services.language_service import detect_user_language
from database.db import start_log, update_log
from models.mongo_plan import MongoPlan
from services.ollama_service import generate_plan
from tools.query_tools import execute_query
from tools.write_tools import prepare_write, write_preview_text


def handle_user_request(db, ai, user_request: str):
    """Coordinate the assistant request from planning to execution."""

    language = detect_user_language(user_request)
    
    log_id = start_log(db, user_request)

    try:
        # Generate a structured plan using Ollama.
        plan = generate_plan(ai, user_request, language)

        if plan.action == "clarify":
            answer = plan.clarification_question.strip()

            if not answer:
                answer = "I need more information to understand your request."

            update_log(
                db,
                log_id,
                {
                    "status": "clarification_needed",
                    "action": plan.action,
                    "collection": plan.collection,
                    "description": plan.description,
                    "answer": answer,
                    "finished_at": datetime.now(timezone.utc),
                },
            )

            return {
                "answer": answer,
                "pending_write": None,
                "pipeline": None,
                "documents": None,
                "log_id": log_id,
            }


        if plan.action == "query":
            answer, pipeline, documents = execute_query(
                db,
                ai,
                user_request,
                plan,
                log_id,
            )

            return {
                "answer": answer,
                "pending_write": None,
                "pipeline": pipeline,
                "documents": documents,
                "log_id": log_id,
            }

        if plan.action in {
            "insert_comment",
            "update_comment",
            "delete_comment",
        }:
            pending = prepare_write(db, plan)
            preview = write_preview_text(pending)

            update_log(
                db,
                log_id,
                {
                    "status": "awaiting_confirmation",
                    "action": plan.action,
                    "collection": plan.collection,
                    "description": plan.description,
                    "pending_write": {
                        "action": pending["action"],
                    },
                    "answer": preview,
                },
            )

            return {
                "answer": preview,
                "pending_write": {
                    "data": pending,
                    "log_id": log_id,
                },
                "pipeline": None,
                "documents": None,
                "log_id": log_id,
            }

        raise ValueError(f"Unsupported action: {plan.action}")

    except Exception as error:
        update_log(
            db,
            log_id,
            {
                "status": "error",
                "error": str(error),
                "finished_at": datetime.now(timezone.utc),
            },
        )

        return {
            "answer": f"An error occurred: {error}",
            "pending_write": None,
            "pipeline": None,
            "documents": None,
            "log_id": log_id,
        }
