
import streamlit as st

from config import (
    MODEL,
    OLLAMA_HOST,
    MONGODB_URI,
    DATABASE_NAME,
)

from database.db import (
    get_mongo_client,
    ensure_log_indexes,
)

from services.ollama_service import get_ollama_client
from services.assistant_service import handle_user_request

from ui.components import (
    render_sidebar,
    render_chat_history,
    render_pending_write,
)


# --------------------------------------------------
# 1. Streamlit configuration
# --------------------------------------------------

st.set_page_config(
    page_title="MFlix NL Assistant",
    page_icon="🎬",
    layout="wide",
)

st.title("🎬 MFlix Natural Language Assistant")
st.caption(
    "Ask questions about the sample_mflix database "
    "using natural language."
)


# --------------------------------------------------
# 2. Check MongoDB configuration
# --------------------------------------------------

if not MONGODB_URI:
    st.error(
        "MongoDB URI is missing. "
        "Check the MONGODB_URI variable in your .env file."
    )
    st.stop()


# --------------------------------------------------
# 3. Connect to MongoDB
# --------------------------------------------------

try:
    mongo_client = get_mongo_client(MONGODB_URI)
    mongo_client.admin.command("ping")

    db = mongo_client[DATABASE_NAME]

    ensure_log_indexes(db)

except Exception as error:
    st.error(f"Could not connect to MongoDB: {error}")
    st.stop()


# --------------------------------------------------
# 4. Connect to Ollama
# --------------------------------------------------

try:
    ai = get_ollama_client(OLLAMA_HOST)

except Exception as error:
    st.error(f"Could not initialize Ollama: {error}")
    st.stop()


# --------------------------------------------------
# 5. Initialize session state
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_write" not in st.session_state:
    st.session_state.pending_write = None


# --------------------------------------------------
# 6. Sidebar
# --------------------------------------------------

render_sidebar(db)


# --------------------------------------------------
# 7. Conversation history
# --------------------------------------------------

render_chat_history(st.session_state.messages)


# --------------------------------------------------
# 8. Pending write confirmation
# --------------------------------------------------

if st.session_state.pending_write is not None:

    write_status = render_pending_write(
        db,
        st.session_state.pending_write,
    )

    if write_status is not None:

        st.session_state.pending_write = None

        if write_status == "confirmed":
            st.session_state.messages.append({
                "role": "assistant",
                "content": "The database modification was completed successfully.",
            })

        elif write_status == "cancelled":
            st.session_state.messages.append({
                "role": "assistant",
                "content": "The operation was cancelled. No changes were made.",
            })

        elif write_status == "error":
            st.session_state.messages.append({
                "role": "assistant",
                "content": "The operation could not be completed. Check the error displayed above.",
            })

        st.rerun()


# --------------------------------------------------
# 9. User input
# --------------------------------------------------

user_request = st.chat_input(
    "Ask something about movies, comments or theaters..."
)


if user_request:

    st.session_state.messages.append({
        "role": "user",
        "content": user_request,
    })

    with st.spinner("Analyzing your request..."):

        result = handle_user_request(
            db,
            ai,
            user_request,
        )

    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "pipeline": result["pipeline"],
        "documents": result["documents"],
    })

    if result["pending_write"] is not None:
        st.session_state.pending_write = result["pending_write"]

    st.rerun()


# --------------------------------------------------
# 10. Language detection
# --------------------------------------------------

from lingua import LanguageDetectorBuilder

# Initialise once, rather than on every Streamlit interaction.
LANGUAGE_DETECTOR = LanguageDetectorBuilder.from_all_languages().build()


def detect_user_language(text: str) -> str:
    detected = LANGUAGE_DETECTOR.detect_language_of(text)

    if detected is None:
        return "the same language used by the user"

    language_names = {
        "BASQUE": "Basque (Euskara Batua)",
        "SPANISH": "Spanish",
        "ENGLISH": "English",
    }

    return language_names.get(
        detected.name,
        detected.name.replace("_", " ").title()
    )
    
