# VulnWatch AI

A local vulnerability intelligence workspace for searching advisories, reviewing evidence and monitoring a declared software inventory.

## Features

- Keyword and semantic search over stored NVD advisories
- Hybrid retrieval and deterministic Research, Risk and Remediation analysis
- AI Assistant with beginner explanations and citation-validated CVE answers
- Software inventory matching and local alerts
- PDF and CSV reports
- Account authentication, revocable sessions and ownership checks

## Stack

React, TypeScript, Vite and Tailwind CSS on the frontend. FastAPI, SQLAlchemy, Alembic and PostgreSQL on the backend. ChromaDB and Sentence Transformers provide local semantic retrieval. Ollama with Qwen 3 4B is an optional local generation provider.

## Project structure

```text
backend/    API, services, retrieval, agents, migrations and tests
frontend/   React application and component tests
docs/       Architecture, security and assistant documentation
scripts/    Local launcher and release utilities
```

## Local setup

Requirements include Python 3.12 or newer, uv, Node.js 22.12 or newer, npm and PostgreSQL. Create a PostgreSQL database named `vulnwatch` and configure a local database user with access to it.

From the project root, copy the example configuration files:

```bash
cp .env.example backend/.env
cp frontend/.env.example frontend/.env
```

Edit `backend/.env` and set `DATABASE_URL` to your own PostgreSQL connection string using the `postgresql+psycopg://` scheme. Keep passwords and API keys out of Git. The examples contain placeholders only.

Install dependencies and create the database schema:

```bash
cd backend
uv sync --locked
.venv/bin/alembic upgrade head
```

A new database has no advisories. To populate it, run the bounded manual sync and build the local search index. These commands require network access to public data sources and the embedding model on first use.

```bash
.venv/bin/python -m app.services.sync --hours 1
.venv/bin/python -m app.retrieval.index
```

Start the API from `backend/`:

```bash
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
```

In another terminal, from `frontend/`:

```bash
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Open http://127.0.0.1:5173 and register a local account. The API documentation is at http://127.0.0.1:8000/docs.

## Optional local AI Assistant

Install Ollama for your operating system, start its local service and pull `qwen3:4b` with `ollama pull qwen3:4b`. Set `LLM_PROVIDER=ollama` in `backend/.env` and `VITE_ENABLE_AI_ASSISTANT=true` in `frontend/.env`. Restart both servers. Keep Ollama bound to loopback. No paid API key is required for this option.

Try “What is CSV?” or ask about a CVE present in your database. General explanations use a local glossary or model knowledge. CVE responses use stored advisory evidence and validation. A missing match cannot establish safety.

The macOS local launcher in `scripts/start-local.sh` additionally expects a project-local Ollama runtime and model under `.work/ollama/`. Those binaries and weights are intentionally excluded from this repository. Use the manual setup above for a fresh installation.

## Tests

```bash
cd backend
VULNWATCH_OFFLINE_TESTS=1 .venv/bin/python -m pytest -q
cd ../frontend
npm test
npm run lint
npm run build
```

Some database-specific tests require a separately configured disposable PostgreSQL test database and are skipped otherwise.

## Documentation

- [Architecture](docs/architecture/README.md)
- [Local AI Assistant](docs/local-assistant.md)
- [Security review](docs/security-review.md)
- [Project summary](docs/university-project-summary.md)

## Limitations

This is an educational local application. It does not scan machines or apply patches. Advisory coverage depends on the data collected. Model explanations can be inaccurate. Review source advisories before acting. Production deployment requires additional security review, HTTPS and operational controls.
