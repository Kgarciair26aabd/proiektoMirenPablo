import streamlit as st
from datetime import datetime, timezone

from database.db import update_log
from tools.write_tools import execute_confirmed_write, write_preview_text


def render_sidebar(db):
    """Render project information and recent assistant logs."""

    with st.sidebar:
        st.title("MFlix NL Assistant")
        st.caption("Natural language assistant for MongoDB")

        st.divider()
        st.subheader("Recent requests")

        try:
            recent_logs = list(
                db.assistant_logs.find(
                    {},
                    {
                        "user_request": 1,
                        "status": 1,
                        "created_at": 1,
                    },
                )
                .sort("created_at", -1)
                .limit(10)
            )

            if not recent_logs:
                st.caption("No requests recorded yet.")

            for log in recent_logs:
                request = log.get("user_request", "Unknown request")
                status = log.get("status", "unknown")
                created_at = log.get("created_at")

                if isinstance(created_at, datetime):
                    date_text = created_at.astimezone().strftime(
                        "%Y-%m-%d %H:%M"
                    )
                else:
                    date_text = ""

                st.caption(f"**{status}** · {date_text}")
                st.write(request)

        except Exception as error:
            st.warning(f"Could not load recent logs: {error}")


def render_chat_history(messages):
    """Display the conversation history and its evidence."""

    for message in messages:
        role = message.get("role", "assistant")
        content = message.get("content", "")

        with st.chat_message(role):
            st.markdown(content)

            pipeline = message.get("pipeline")
            documents = message.get("documents")

            if pipeline is not None:
                with st.expander("Generated aggregation"):
                    st.json(pipeline)

            if documents is not None:
                with st.expander(
                    f"MongoDB results ({len(documents)} documents)"
                ):
                    st.json(documents)


def render_evidence(pipeline=None, documents=None):
    """Display query evidence separately when needed."""

    if pipeline is not None:
        with st.expander("Generated aggregation"):
            st.json(pipeline)

    if documents is not None:
        with st.expander(f"MongoDB results ({len(documents)} documents)"):
            st.json(documents)


def render_pending_write(db, pending_write):
    """Show a write preview and request explicit user confirmation."""

    if not pending_write:
        return None

    pending_data = pending_write["data"]
    log_id = pending_write["log_id"]

    st.warning("This operation will modify the database.")
    st.markdown(write_preview_text(pending_data))

    confirm_col, cancel_col = st.columns(2)

    with confirm_col:
        confirmed = st.button(
            "Confirm",
            type="primary",
            use_container_width=True,
        )

    with cancel_col:
        cancelled = st.button(
            "Cancel",
            use_container_width=True,
        )

    if confirmed:
        try:
            result = execute_confirmed_write(db, pending_data)

            update_log(
                db,
                log_id,
                {
                    "status": "completed",
                    "write_result": result,
                    "finished_at": datetime.now(timezone.utc),
                },
            )

            st.success("The operation was completed successfully.")
            return "confirmed"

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

            st.error(f"The operation could not be completed: {error}")
            return "error"

    if cancelled:
        update_log(
            db,
            log_id,
            {
                "status": "cancelled",
                "finished_at": datetime.now(timezone.utc),
            },
        )

        st.info("The operation was cancelled. No changes were made.")
        return "cancelled"

    return None