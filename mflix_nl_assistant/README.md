# MongoDB Natural Language Assistant — sample_mflix

A Streamlit chat application that uses a **local Ollama model (`qwen2.5:7b`)** to translate natural-language requests into validated MongoDB aggregation pipelines and summarize database results. It does not require an OpenAI API key or send prompts to the OpenAI API.

## Requirements

- Python 3.10+
- MongoDB running locally, or a MongoDB Atlas connection string
- [Ollama](https://ollama.com/download) installed and running
- The `qwen2.5:7b` model downloaded in Ollama

## 1. Download the Ollama model

Open a terminal and run:

```bash
ollama pull qwen2.5:7b
ollama list
```

Make sure the Ollama service is running. On systems where Ollama does not start automatically, start it in a separate terminal:

```bash
ollama serve
```

By default, the application connects to Ollama at `http://localhost:11434`.

## 2. Prepare MongoDB

Make sure MongoDB is running and that the `sample_mflix` database is available. The project is configured for a local MongoDB server by default:

```text
mongodb://localhost:27017/
```

You can instead use a MongoDB Atlas connection string by changing `MONGODB_URI` in `.env`. The configured MongoDB user needs permission to read the supported collections, insert/update/delete comments, and write assistant logs.

## 3. Configure the application

From the project directory, create and activate a virtual environment:

```bash
python -m venv .venv
```

Activate it:

- Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and adjust the MongoDB URI if needed. The default configuration is:

```dotenv
MONGODB_URI="mongodb://localhost:27017/"
MONGODB_DATABASE=sample_mflix
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b
```

Keep `.env` private and do not commit it to GitHub. No OpenAI API key is needed.

## 4. Start the Streamlit app

Run this from the project directory, with MongoDB and Ollama running:

```bash
streamlit run app.py
```

The app checks that MongoDB and the Ollama server are reachable during startup. If Ollama cannot find the model, download it with `ollama pull qwen2.5:7b`.

## What the application does

1. Accepts natural-language questions in a Streamlit chat interface.
2. Sends the request to local Ollama. The model returns a structured plan constrained by the `MongoPlan` Pydantic JSON schema.
3. Validates the generated aggregation pipeline against an allowlist before executing it in MongoDB.
4. Sends the returned MongoDB documents to the local model to produce a grounded answer. The model is instructed not to add facts that are absent from the returned documents.
5. Restricts insert/update/delete operations to the `comments` collection and requires explicit user confirmation before changing data.
6. Stores requests, model plans, generated pipelines, status, result counts, timing, and write details in `sample_mflix.assistant_logs`.
7. Shows the generated aggregation and raw database results in the UI for manual verification.

## Scope and safety choices

- Read collections: `movies`, `comments`, `theaters`, `embedded_movies`.
- Write access: `comments` only, with a confirmation step.
- `users` and `sessions` are excluded because they can contain credentials or session tokens.
- Update/delete require the exact comment ObjectId. The assistant does not guess IDs.
- The model cannot execute arbitrary Python, JavaScript, or MongoDB write stages.
- The Streamlit application talks to the Ollama server configured by `OLLAMA_HOST`. For a fully local setup, use the local default host and do not expose the Ollama server to untrusted networks.

## Example prompts

- `Show me five movies from 1995.`
- `What are the 10 highest-rated movies in the database?`
- `Count movies by genre.`
- `Find the comments for the movie The Matrix.`
- `Add a comment to The Matrix by Demo User saying Great film.`
- `Edit comment <24-character ObjectId> and change its text to Excellent film.`
- `Delete comment <24-character ObjectId>.`

For add/edit/delete, the app displays a preview. The write only runs after pressing **Confirm change**.

## Logging

The `assistant_logs` collection stores the original user request, generated plan, generated aggregation (or an empty list for writes), status, result count, timing, answer and any write preview/result.
