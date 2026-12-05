# Expense Tracker

A personal expense and monthly category budget tracker built with **FastAPI**, **PostgreSQL**, **SQLAlchemy (async / `asyncpg`)**, **Alembic**, and **Jinja2 + HTMX + Tailwind CSS**.

## Features

- **Authentication & User Isolation:** Per-user data isolation with Argon2 password hashing, JWT authentication supporting both `Bearer` tokens and `HttpOnly` cookies, and browser sign-in/registration (`/dashboard/login` and `/dashboard/register`).
- **Monthly Budget Tracking & Summaries:** Upsert monthly category budgets and compute monthly spend summaries and budget utilization metrics.
- **HTMX-Powered Dashboard:** Responsive dashboard with KPI cards, category budget progress bars, dynamic expense creation/deletion, and live category and date-range table filtering (`/dashboard/expenses`).
- **Async Migrations & Docker Support:** Async SQLAlchemy `alembic/env.py` setup for schema migrations alongside a multi-stage `Dockerfile` and `docker-compose.yml`.

## Tech Stack

- **Backend:** FastAPI, Pydantic v2, SQLAlchemy (async), `asyncpg`, Alembic
- **Security & Auth:** PyJWT / JWT tokens, Argon2 (`pwdlib` / `argon2-cffi`)
- **Frontend:** Jinja2 templates, HTMX, Tailwind CSS
- **Database & Tooling:** PostgreSQL, `uv`, Docker / Docker Compose

## Project Structure

```text
expense_tracker/
├── alembic/
│   ├── versions/
│   ├── env.py
│   └── script.py.mako
├── app/
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── budgets.py
│   │   ├── dashboard.py
│   │   ├── expenses.py
│   │   └── summaries.py
│   ├── templates/
│   │   ├── partials/
│   │   │   ├── dashboard_content.html
│   │   │   └── expense_table.html
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   └── login.html
│   ├── __init__.py
│   ├── config.py
│   ├── db.py
│   ├── deps.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   └── security.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   └── test_expense_tracker.py
├── .env
├── .env.example
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml

Setup & Local Development
1. Configure Environment Variables

Create a .env file in the project root (matching .env.example):
Code snippet

DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/expense_tracker
JWT_SECRET_KEY=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

2. Install Dependencies & Run Migrations

From the project root:
Bash

uv sync
uv run alembic revision --autogenerate -m "initial schema"
uv run alembic upgrade head

3. Start the Application
Bash

uv run uvicorn app.main:app --reload

    Browser Dashboard & Auth: http://127.0.0.1:8000/dashboard/login (or /dashboard)

    Interactive API Docs: http://127.0.0.1:8000/docs

Running with Docker
Bash

docker compose up --build

Running Tests
Bash

uv run pytest
