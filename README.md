# Compliance Copilot

**Evidence-grounded question answering over compliance and policy documents —
with citations you can trace, and a refusal instead of a guess when the
documents don't support an answer.**

[![CI](https://github.com/San7122/Compliance-Copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/San7122/Compliance-Copilot/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Compliance Copilot is a Retrieval-Augmented Generation (RAG) system for
questions like *"How long must these records be retained?"* — where a
plausible-sounding answer is not good enough. It retrieves evidence from a
controlled document corpus, checks which legal entity and document version
apply, generates an answer only from that evidence, verifies the citations
against the database, and refuses when the evidence is insufficient.

> **Status:** early-stage open-source project, actively maintained by its
> author. It has no production users yet; the five documents in
> [`docs_sample_fabricated/`](docs_sample_fabricated/) are fictional samples
> so a fresh clone runs out of the box. Development and evaluation also used
> a larger fictional 26-document corpus that is **not included** in this
> repository — figures from it are labelled where they appear in the docs.

## Who it's for

Small teams that need auditable answers from their own policy documents —
retention periods, reporting deadlines, entity-specific rules — without
enterprise compliance tooling, and without trusting an LLM's general
knowledge. It is a self-hostable reference implementation, not a hosted
service and not legal advice.

## Key features

- **Evidence-grounded answers** — the model answers only from retrieved
  chunks; structured output is validated before anything is returned.
- **Database-backed citations** — document, clause, page, version and status
  are copied from the stored chunk record, never invented by the model.
  Citation excerpts are verified against the source text, including a
  numeric guard: numbers in a quote must appear in the cited chunk.
- **Safe refusal** — *"I don't know based on the provided documents"* with a
  machine-readable reason (`no_relevant_evidence`, `model_declined`, or
  `citations_unverified`) instead of an unsupported compliance statement.
- **Entity-aware retrieval** — group-level and subsidiary requirements can
  differ; an explicit entity scope wins over anything inferred from the
  question.
- **Current vs superseded handling** — superseded documents are excluded
  from normal answers and only become eligible for historical questions.
- **Explainable reranking** — 20 candidates are retrieved, filtered for
  applicability and status, then reranked by named signals (entity, status,
  document type, similarity) down to 5 evidence chunks. There is no hard
  `POLICY > SOP > GUIDANCE` hierarchy; authority is a signal, not a rule.
- **Clause-aware chunking** — one chunk per numbered clause where the
  document provides them, so citations point at a specific obligation.
- **Idempotent ingestion** — unchanged files are hash-matched and skipped,
  not re-embedded; one malformed document fails in isolation.
- **Query logging** — every query records grounded status, refusal reason,
  retrieved chunk IDs, latency, tokens and indicative cost.

## Quickstart

Prerequisites: Docker with Compose, and an OpenAI API key (used for both
embeddings and generation; expect small per-query API costs).

```bash
git clone https://github.com/San7122/Compliance-Copilot.git
cd Compliance-Copilot
cp .env.example .env
```

Edit `.env` and set `EMBEDDING_API_KEY` to your OpenAI key. That single key
is enough to start: generation (`gpt-4o-mini`) falls back to it when
`LLM_API_KEY` is unset. Never commit `.env`.

```bash
docker compose up -d
docker compose ps
curl -s http://localhost:8000/health
```

This starts three services — PostgreSQL + pgvector (`db`), the FastAPI
backend (`backend`, port 8000) and the React frontend (`frontend`, port
5173). On startup the backend ingests the five fictional sample documents in
`docs_sample_fabricated/`; ingestion is idempotent, so restarts are cheap.

Open <http://localhost:5173> and try:

- *"How long are invoices and payment records retained?"* — seven years,
  per the sample Data Retention Policy, with a citation.
- *"What monthly stipend is paid for home internet?"* — not in the sample
  documents, so the system should refuse rather than invent a figure.

To use your own corpus, set `DOCS_HOST_DIR` in `.env` to a folder of `.pdf`
/ `.md` policy documents and restart the backend. See
[`CORPUS_README.md`](CORPUS_README.md) for what makes a corpus work well
(entity headers, numbered clauses, superseded versions).

### Configuration

[`.env.example`](.env.example) is the template; the important variables:

| Variable | Required? | Purpose |
|---|---|---|
| `EMBEDDING_API_KEY` | **Yes** | OpenAI key for embeddings (`text-embedding-3-small`, 384 dimensions). `OPENAI_API_KEY` is accepted as a fallback name. |
| `LLM_API_KEY` | No | OpenAI key for generation; falls back to `EMBEDDING_API_KEY`. |
| `LLM_MODEL` | No | Generation model, default `gpt-4o-mini`. |
| `DOCS_HOST_DIR` | No | Host folder of documents to ingest; defaults to `./docs_sample_fabricated`. |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | No | Database credentials; local defaults are provided. Change the password for anything beyond local use. |
| `POSTGRES_HOST_PORT` | No | Host port for Postgres, default `5432`; change it if you already run Postgres locally. |
| `CANDIDATE_K` / `TOP_K` | No | Candidates retrieved before reranking (20) vs evidence sent to the model (5). |
| `MIN_SIMILARITY` / `CITATION_MIN_MATCH` | No | Relevance floor (0.25) and citation-excerpt match threshold (0.85). |

## How it works

Two pipelines, deliberately separated (see [`DESIGN.md`](DESIGN.md) for the
reasoning behind each decision):

```text
Ingestion (offline, writes)          Query (online, reads)
───────────────────────────          ────────────────────────────────
PDF/Markdown documents               Question (+ optional entity)
  → extraction + metadata              → entity scope + intent
  → clause-aware chunking              → query embedding
  → OpenAI embeddings                  → pgvector search (20 candidates)
  → PostgreSQL + pgvector              → applicability/status filtering
                                       → explainable reranking (top 5)
                                       → gpt-4o-mini, structured output
                                       → grounding + citation verification
                                       → answer with citations, or refusal
```

Stack: Python + FastAPI backend, PostgreSQL with pgvector, OpenAI
embeddings and generation, React + Vite frontend, Docker Compose for local
deployment.

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | Service health check. |
| `POST /api/query` | Ask a question: `{"question": "...", "entity": "..."}` (`entity` optional). Returns answer, citations, confidence, grounded status, refusal reason and retrieval metadata. |
| `POST /api/ingest` | Re-run ingestion over the mounted corpus (idempotent). |
| `GET /api/history` | Past queries from the query log. |

```bash
curl -s http://localhost:8000/api/query \
  -H 'Content-Type: application/json' \
  -d '{"question": "How long are invoices and payment records retained?"}'
```

## Project structure

```text
backend/                  FastAPI service (Python 3.11)
  app/
    api/routes/           health, query, ingestion endpoints
    ingestion/            extraction, clause chunking, embedding, pipeline
    query/                applicability, governing evidence, reranking, pipeline
    citations/            database-backed citation mapping
    verification.py       grounding and citation-excerpt verification
    retrieval.py          pgvector candidate retrieval
    llm.py                provider-isolated generation (OpenAI)
  tests/                  pytest suite (api, ingestion, query, retrieval)
frontend/                 React + Vite UI
eval/                     evaluation questions and runner
docs_sample_fabricated/   five fictional sample policies (default corpus)
docker-compose.yml        db + backend + frontend
```

## Testing and evaluation

Backend tests need no database, API keys or network — external services are
stubbed at their boundaries. Setup is in
[`CONTRIBUTING.md`](CONTRIBUTING.md); then, from `backend/`:

```bash
python -m pytest tests -q
```

Current fresh-clone baseline (December 2026): **216 passed, 19 skipped,
0 failed**. The skipped tests need the larger fictional development corpus,
which is not in this repository; with it present, all 235 tests run. CI runs
the same suite on pushes to `main` and on pull requests.

The evaluation suite in [`eval/`](eval/) measures refusal accuracy,
retrieval hit rate, citation correctness and answer correctness against
labelled questions. Note that `eval/questions.yaml` targets the development
corpus, so it will not pass against the five sample documents — write
questions for whichever corpus you ingest. Results from the development
corpus are recorded in [`CURRENT_STATUS.md`](CURRENT_STATUS.md).

## Limitations

Honest list; detail in
[`CURRENT_STATUS.md`](CURRENT_STATUS.md#14-known-limitations):

- **No adoption yet** — early-stage, single maintainer, no production users.
- **Confidence is not calibrated** — it is a bounded application-level score,
  not a probability fitted on labelled data.
- **Governing-document logic is corpus-specific** — retention precedence is
  keyed to a specific schedule document; the general version is explicit
  metadata (tracked in the issues).
- **Historical retrieval can miss** — a superseded document sometimes fails
  to enter the candidate set; the system then refuses safely rather than
  guessing.
- **Intent detection is pattern-based** — unusual historical phrasing may
  not be recognised.
- **No auth or rate limiting** — suitable for local/self-hosted evaluation,
  not for exposing to the internet as-is.
- **Tests stub the LLM** — mocked tests cannot prove real-model behaviour;
  live smoke tests and evaluation cover that gap only partially.

## Roadmap

Tracked as GitHub issues:
[historical retrieval](https://github.com/San7122/Compliance-Copilot/issues/1),
[evidence diversity (MMR)](https://github.com/San7122/Compliance-Copilot/issues/2),
[explicit governing-document metadata](https://github.com/San7122/Compliance-Copilot/issues/3),
[confidence calibration and retrieval metrics](https://github.com/San7122/Compliance-Copilot/issues/4),
and [hybrid keyword + vector retrieval](https://github.com/San7122/Compliance-Copilot/issues/5).
Longer-term directions are listed in
[`DESIGN.md`](DESIGN.md#14-future-directions).

## Documentation

- [`DESIGN.md`](DESIGN.md) — why the system is built this way: chunking,
  reranking, citations, abstention, scaling, database schema.
- [`CURRENT_STATUS.md`](CURRENT_STATUS.md) — verified baseline, evaluation
  results and known limitations against the development corpus.
- [`DEMO.md`](DEMO.md) — ordered demo runbook with expected outputs.
- [`CORPUS_README.md`](CORPUS_README.md) — what the development corpus
  contains and how to build a test set from your own documents.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — local setup, running tests, pull
  request guidelines.
- [`SECURITY.md`](SECURITY.md) — how to report vulnerabilities privately.

## Contributing, security and licence

Contributions are welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md). Please
preserve the core guarantees: answers grounded in retrieved evidence,
citations traceable to the database, and refusal over guessing. Report
suspected vulnerabilities privately as described in
[`SECURITY.md`](SECURITY.md), not in a public issue.

Licensed under the MIT License — see [`LICENSE`](LICENSE). The sample
documents are fictional and provided for local testing.

Maintained by [Sanjana Thakur](https://github.com/San7122).

> Retrieve carefully. Apply the right scope. Rank the evidence. Verify the
> answer. Cite the source. Refuse when the evidence is insufficient.
