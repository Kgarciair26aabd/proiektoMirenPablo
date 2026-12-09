import json
import time
from datetime import datetime, timezone

from bson import json_util
from pymongo.errors import PyMongoError

from config import QUERY_COLLECTIONS, ALLOWED_STAGES, FORBIDDEN_KEYS
from services.ollama_service import generate_grounded_answer


def _reject_forbidden(value) -> None:
    """Reject dangerous MongoDB operators and invalid lookup collections."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key in FORBIDDEN_KEYS:
                raise ValueError(f"Forbidden MongoDB operator: {key}")

            if key == "$lookup" and isinstance(child, dict):
                lookup_collection = child.get("from")

                if lookup_collection not in QUERY_COLLECTIONS:
                    raise ValueError(
                        f"Collection not allowed in $lookup: {lookup_collection}"
                    )

            _reject_forbidden(child)

    elif isinstance(value, list):
        for item in value:
            _reject_forbidden(item)


def _validate_pipeline_stages(pipeline: list, depth: int = 0) -> list:
    """Validate aggregation stages and apply safety limits."""
    if depth > 3:
        raise ValueError("Aggregation pipeline is too deeply nested.")

    if len(pipeline) > 12:
        raise ValueError("Aggregation pipeline has too many stages.")

    for stage in pipeline:
        if not isinstance(stage, dict) or len(stage) != 1:
            raise ValueError(
                "Each aggregation stage must be an object with exactly one key."
            )

        stage_name, stage_value = next(iter(stage.items()))

        if stage_name not in ALLOWED_STAGES:
            raise ValueError(f"Aggregation stage not allowed: {stage_name}")

        if stage_name == "$limit":
            if (
                not isinstance(stage_value, int)
                or isinstance(stage_value, bool)
                or stage_value < 1
                or stage_value > 100
            ):
                raise ValueError("$limit must be an integer between 1 and 100.")

        elif stage_name == "$skip":
            if (
                not isinstance(stage_value, int)
                or isinstance(stage_value, bool)
                or stage_value < 0
                or stage_value > 10000
            ):
                raise ValueError("$skip must be an integer between 0 and 10000.")

        elif stage_name == "$sample":
            if not isinstance(stage_value, dict):
                raise ValueError("$sample must contain an object.")

            sample_size = stage_value.get("size")

            if (
                not isinstance(sample_size, int)
                or isinstance(sample_size, bool)
                or sample_size < 1
                or sample_size > 100
            ):
                raise ValueError("$sample size must be between 1 and 100.")

        elif stage_name == "$lookup" and isinstance(stage_value, dict):
            nested_pipeline = stage_value.get("pipeline")

            if nested_pipeline is not None:
                if not isinstance(nested_pipeline, list):
                    raise ValueError("$lookup pipeline must be a list.")

                stage_value["pipeline"] = _validate_pipeline_stages(
                    nested_pipeline,
                    depth + 1,
                )

    if not any("$limit" in stage for stage in pipeline):
        pipeline.append({"$limit": 25})

    return pipeline


def validate_pipeline(pipeline_json: str) -> list:
    """Parse and validate a JSON aggregation pipeline."""
    try:
        pipeline = json.loads(pipeline_json)
    except json.JSONDecodeError as error:
        raise ValueError("The generated aggregation is not valid JSON.") from error

    if not isinstance(pipeline, list):
        raise ValueError("The aggregation pipeline must be a list.")

    _reject_forbidden(pipeline)

    return _validate_pipeline_stages(pipeline)


def to_jsonable(value):
    """Convert BSON values into JSON-compatible Python values."""
    return json.loads(json_util.dumps(value))


def execute_query(db, ai, user_request: str, plan, log_id):
    """Validate and execute a read-only MongoDB aggregation."""
    if plan.collection not in QUERY_COLLECTIONS:
        raise ValueError(
            f"Collection not allowed for queries: {plan.collection}"
        )

    pipeline = validate_pipeline(plan.pipeline_json)

    db.assistant_logs.update_one(
        {"_id": log_id},
        {
            "$set": {
                "action": plan.action,
                "collection": plan.collection,
                "description": plan.description,
                "generated_aggregation": to_jsonable(pipeline),
            }
        },
    )

    start_time = time.perf_counter()

    documents = list(
        db[plan.collection].aggregate(
            pipeline,
            maxTimeMS=10000,
            allowDiskUse=False,
        )
    )

    execution_ms = round((time.perf_counter() - start_time) * 1000)

    answer = generate_grounded_answer(
        ai,
        user_request,
        to_jsonable(documents),
    )

    db.assistant_logs.update_one(
        {"_id": log_id},
        {
            "$set": {
                "status": "completed",
                "result_count": len(documents),
                "execution_ms": execution_ms,
                "answer": answer,
                "finished_at": datetime.now(timezone.utc),
            }
        },
    )

    return answer, pipeline, documents