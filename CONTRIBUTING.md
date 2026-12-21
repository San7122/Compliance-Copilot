# Contributing to Compliance Copilot

Thanks for your interest in this early-stage open-source project. Bug reports, documentation fixes and focused pull requests are welcome.

## Project layout

- `backend/` — FastAPI service, ingestion, retrieval, answer generation and tests (Python 3.11).
- `frontend/` — Streamlit user interface.
- `eval/` — evaluation questions and scripts.
- `docs_sample_fabricated/` — fictional sample documents for local testing. Do not add real client, company or personal documents to this repository.

## Local setup

The full stack (PostgreSQL with pgvector, backend and frontend) is described in the README. In short:

1. Copy `.env.example` to `.env` and fill in your own values. Never commit `.env` or API keys.
2. Start the database: `docker compose up -d db`
3. Install backend dependencies in a virtual environment:

   ```bash
   cd backend
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt -r requirements-dev.txt
   ```

4. Run the backend from `backend/`: `uvicorn app.main:app --reload --port 8000`
5. Run the frontend from `frontend/` after installing `frontend/requirements.txt`: `streamlit run app.py`

See the README for ingestion, database initialisation and configuration details. The sample corpus is fictional; see `CORPUS_README.md`.

## Running tests

From `backend/`, with the virtual environment active:

```bash
python -m pytest tests -q
```

The test suite covers ingestion, retrieval, query planning, confidence and API behaviour with fakes/mocks where external services would otherwise be needed. Please add or update tests for behaviour you change, and make sure the suite passes before opening a pull request. Continuous integration runs the same backend test command on pushes and pull requests.

## Pull requests

- Keep changes focused and explain the problem, the change and how you tested it.
- Do not commit secrets, real compliance documents, generated indexes, virtual environments or local databases.
- Preserve the project's core guarantees: answers must be grounded in retrieved evidence, citations must be traceable, and the system should refuse rather than guess when evidence is insufficient.
- By contributing, you agree that your contribution is licensed under the MIT License in `LICENSE`.

## Reporting bugs and requesting features

Please use the GitHub issue templates. For security issues, follow `SECURITY.md` instead of opening a public issue.
