<div align="center">

# ⚒️ apiforge

**A production-shaped FastAPI starter you can build on — not a boilerplate to copy.**

JWT auth · async SQLAlchemy · rate limiting · structured logging · health checks

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/davidballesteross/apiforge/ci.yml?branch=main)](../../actions)

</div>

---

## Overview

`apiforge` wires together the pieces every real API needs, so you can start from
working auth and a clean architecture instead of an empty `main.py`. Everything
is built around an **application factory** (`create_app`) and configuration via
**environment variables**, which keeps it testable and deployable.

## What's inside

| Concern | Implementation |
|---------|----------------|
| ⚙️ **Config**        | `pydantic-settings`, env-prefixed, `.env` support |
| 🔑 **Auth**          | Register + OAuth2 password login, **JWT** (PyJWT), bcrypt hashing |
| 🗄️ **Database**      | Async **SQLAlchemy 2.0** (`AsyncSession`), SQLite out of the box |
| 🧱 **Architecture**  | App factory, routers, dependencies, per-request DB session |
| 🚦 **Rate limiting** | Sliding-window middleware with `429` + `Retry-After` |
| 🧾 **Errors**        | Uniform `{"error": {code, message}}` envelope everywhere |
| 📝 **Logging**       | Structured JSON logs with a per-request correlation id |
| ❤️ **Health**        | `/health` (liveness) and `/ready` (DB check) probes |
| 📚 **Docs**          | Auto OpenAPI at `/docs` and `/redoc` |
| ✅ **Tests**         | Full `pytest` suite via FastAPI's `TestClient` |

## Quick start

```bash
git clone https://github.com/davidballesteross/apiforge
cd apiforge
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

cp .env.example .env            # then edit APIFORGE_JWT_SECRET
python -m apiforge              # serves on http://127.0.0.1:8000
```

Open http://127.0.0.1:8000/docs for the interactive API documentation.

## Try the API

```bash
# 1. Register
curl -X POST localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"me@example.com","password":"password123"}'

# 2. Log in to get a token
TOKEN=$(curl -s -X POST localhost:8000/auth/token \
  -d "username=me@example.com&password=password123" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 3. Call a protected endpoint
curl localhost:8000/users/me -H "Authorization: Bearer $TOKEN"
```

## Endpoints

| Method | Path | Auth | Description |
|--------|------|:----:|-------------|
| `GET`  | `/`             |  –  | Service metadata |
| `GET`  | `/health`       |  –  | Liveness probe |
| `GET`  | `/ready`        |  –  | Readiness probe (checks the DB) |
| `POST` | `/auth/register`|  –  | Create an account |
| `POST` | `/auth/token`   |  –  | Get a JWT access token |
| `GET`  | `/users/me`     |  ✅  | The current user |
| `GET`  | `/users`        |  ✅  | List users (paginated) |

## Project layout

```
apiforge/
├── apiforge/
│   ├── app.py          # create_app() factory + lifespan
│   ├── config.py       # Settings (pydantic-settings)
│   ├── db.py           # async engine, session, Base
│   ├── models.py       # SQLAlchemy models
│   ├── schemas.py      # Pydantic schemas
│   ├── security.py     # bcrypt + JWT
│   ├── deps.py         # DI: settings, session, current_user
│   ├── errors.py       # exception handlers + error envelope
│   ├── logging.py      # structured logging
│   ├── middleware.py   # request-id, timing, rate limiter
│   └── routers/        # auth, users, health
├── tests/              # pytest suite
├── .env.example
└── pyproject.toml
```

## Configuration

Every option is an environment variable prefixed with `APIFORGE_` (see
[`.env.example`](.env.example)): `ENV`, `DATABASE_URL`, `JWT_SECRET`,
`JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `RATE_LIMIT_REQUESTS`,
`RATE_LIMIT_WINDOW_SECONDS`, `LOG_LEVEL`, `LOG_JSON`.

## Production notes

- **Secrets:** set a strong `APIFORGE_JWT_SECRET` (`openssl rand -hex 32`).
  With `APIFORGE_ENV=production` the app refuses to start if the secret is the
  default or shorter than 32 characters.
- **Migrations:** tables are auto-created for convenience. For real deployments
  add [Alembic](https://alembic.sqlalchemy.org/) and remove `create_all`.
- **Database:** swap SQLite for Postgres with
  `APIFORGE_DATABASE_URL=postgresql+asyncpg://user:pass@host/db` (add `asyncpg`).
- **Rate limiting:** the in-memory limiter is per-process; use Redis behind
  multiple workers.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

## License

Released under the [MIT License](LICENSE). © ballesteross.
