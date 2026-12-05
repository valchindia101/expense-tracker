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
