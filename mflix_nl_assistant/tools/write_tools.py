
import re
from datetime import datetime, timezone

from bson import ObjectId

from config import WRITE_COLLECTION


def prepare_write(db, plan):
    """Prepare a comment write operation without executing it."""

    if plan.collection != WRITE_COLLECTION:
        raise ValueError("Write operations are only allowed in comments.")

    collection = db[WRITE_COLLECTION]

    if plan.action == "insert_comment":
        if not plan.movie_title.strip():
            raise ValueError("Movie title is required.")

        if not plan.author_name.strip():
            raise ValueError("Author name is required.")

        if not plan.comment_text.strip():
            raise ValueError("Comment text is required.")

        if len(plan.comment_text) > 5000:
            raise ValueError("Comment text is too long (maximum 5000 characters).")

        if len(plan.author_email) > 254:
            raise ValueError("Author email is too long.")

        movie_matches = list(
            db.movies.find(
                {
                    "title": {
                        "$regex": f"^{re.escape(plan.movie_title.strip())}$",
                        "$options": "i",
                    }
                },
                {"_id": 1, "title": 1},
            ).limit(2)
        )

        if len(movie_matches) == 0:
            raise ValueError("No movie found with that exact title.")

        if len(movie_matches) > 1:
            raise ValueError(
                "Multiple movies have that title. Please provide a more specific title."
            )

        return {
            "action": "insert",
            "movie_id": movie_matches[0]["_id"],
            "movie_title": movie_matches[0]["title"],
            "name": plan.author_name.strip(),
            "email": plan.author_email.strip(),
            "text": plan.comment_text.strip(),
        }

    if plan.action in {"update_comment", "delete_comment"}:
        try:
            comment_id = ObjectId(plan.comment_id)
        except Exception as error:
            raise ValueError("A valid comment ObjectId is required.") from error

        comment = collection.find_one({"_id": comment_id})

        if comment is None:
            raise ValueError("Comment not found.")

        if plan.action == "update_comment":
            if not plan.new_text.strip():
                raise ValueError("New comment text cannot be empty.")

            if len(plan.new_text) > 5000:
                raise ValueError("New comment text is too long.")

            return {
                "action": "update",
                "comment_id": comment_id,
                "old_text": comment.get("text", ""),
                "new_text": plan.new_text.strip(),
                "author": comment.get("name", "Unknown"),
            }

        return {
            "action": "delete",
            "comment_id": comment_id,
            "old_text": comment.get("text", ""),
            "author": comment.get("name", "Unknown"),
        }

    raise ValueError("Unsupported write action.")


def execute_confirmed_write(db, pending):
    """Execute a write operation only after user confirmation."""

    collection = db[WRITE_COLLECTION]
    action = pending["action"]

    if action == "insert":
        result = collection.insert_one({
            "movie_id": pending["movie_id"],
            "name": pending["name"],
            "email": pending["email"],
            "text": pending["text"],
            "date": datetime.now(timezone.utc),
        })

        return {
            "action": "insert",
            "inserted_id": str(result.inserted_id),
        }

    if action == "update":
        result = collection.update_one(
            {"_id": pending["comment_id"]},
            {"$set": {"text": pending["new_text"]}},
        )

        if result.matched_count != 1:
            raise ValueError("The comment could not be found for updating.")

        return {
            "action": "update",
            "modified_count": result.modified_count,
        }

    if action == "delete":
        result = collection.delete_one(
            {"_id": pending["comment_id"]}
        )

        if result.deleted_count != 1:
            raise ValueError("The comment could not be found for deletion.")

        return {
            "action": "delete",
            "deleted_count": result.deleted_count,
        }

    raise ValueError("Unsupported write action.")


def write_preview_text(pending):
    """Generate a human-readable preview before confirmation."""

    action = pending["action"]

    if action == "insert":
        return (
            f"Insert a new comment for the movie "
            f"'{pending['movie_title']}' by {pending['name']}?\n\n"
            f"Comment: {pending['text']}"
        )

    if action == "update":
        return (
            f"Update the comment written by {pending['author']}?\n\n"
            f"Previous text: {pending['old_text']}\n\n"
            f"New text: {pending['new_text']}"
        )

    if action == "delete":
        return (
            f"Delete the comment written by {pending['author']}?\n\n"
            f"Comment: {pending['old_text']}"
        )

    return "Unknown write operation."
