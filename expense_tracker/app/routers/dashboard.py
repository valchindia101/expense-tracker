# app/routers/dashboard.py
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from fastapi import APIRouter, Form, Query, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import CurrentUser, DbSession
from app.models import CategoryBudget, Expense, User
from app.routers.summaries import get_monthly_summary
from app.schemas import UserCreate, normalize_category
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
templates = Jinja2Templates(directory="app/templates")


def _current_month() -> str:
    return datetime.now().strftime("%Y-%m")


async def _load_dashboard_context(
    db: AsyncSession,
    user: User,
    month: str,
    limit: int = 25,
) -> dict:
    summary = await get_monthly_summary(current_user=user, db=db, month=month)
    expenses_stmt = (
        select(Expense)
        .where(Expense.user_id == user.id)
        .order_by(Expense.spent_at.desc(), Expense.id.desc())
        .limit(limit)
    )
    expenses = list((await db.execute(expenses_stmt)).scalars().all())
    return {
        "month": month,
        "summary": summary,
        "expenses": expenses,
    }


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "login.html")


@router.post("/login")
async def login(
    request: Request,
    db: DbSession,
    email: str = Form(...),
    password: str = Form(...),
) -> Response:
    normalized_email = email.strip().lower()
    result = await db.execute(select(User).where(User.email == normalized_email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "error": "Invalid email or password",
                "active_tab": "login",
                "login_email": email,
            },
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    token = create_access_token(user.id)
    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax")
    return response


@router.post("/register")
async def register_submit(
    request: Request,
    db: DbSession,
    email: str = Form(...),
    password: str = Form(...),
) -> Response:
    try:
        payload = UserCreate(email=email.strip().lower(), password=password)
    except ValidationError as exc:
        first_error = exc.errors()[0]["msg"] if exc.errors() else "Invalid registration details"
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "register_error": first_error,
                "active_tab": "register",
                "register_email": email,
            },
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none() is not None:
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "register_error": "An account with this email already exists.",
                "active_tab": "register",
                "register_email": payload.email,
            },
            status_code=status.HTTP_409_CONFLICT,
        )

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(user.id)
    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax")
    return response


@router.post("/logout")
async def logout() -> RedirectResponse:
    response = RedirectResponse(url="/dashboard/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("access_token")
    return response


@router.get("", response_class=HTMLResponse)
async def dashboard_home(
    request: Request,
    current_user: CurrentUser,
    db: DbSession,
    month: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    selected_month = month or _current_month()
    context = await _load_dashboard_context(db=db, user=current_user, month=selected_month)
    context.update({"user": current_user, "today": date.today().isoformat()})
    return templates.TemplateResponse(request, "dashboard.html", context)


@router.post("/expenses", response_class=HTMLResponse)
async def htmx_add_expense(
    request: Request,
    current_user: CurrentUser,
    db: DbSession,
    category: str = Form(...),
    amount: Decimal = Form(...),
    spent_at: date = Form(...),
    note: str = Form(""),
    month: str = Form(...),
) -> HTMLResponse:
    expense = Expense(
        user_id=current_user.id,
        category=normalize_category(category),
        amount=amount,
        spent_at=spent_at,
        note=note.strip() or None,
    )
    db.add(expense)
    await db.commit()

    context = await _load_dashboard_context(db=db, user=current_user, month=month)
    return templates.TemplateResponse(request, "partials/dashboard_content.html", context)


@router.post("/budgets", response_class=HTMLResponse)
async def htmx_upsert_budget(
    request: Request,
    current_user: CurrentUser,
    db: DbSession,
    category: str = Form(...),
    monthly_limit: Decimal = Form(...),
    month: str = Form(...),
) -> HTMLResponse:
    clean_cat = normalize_category(category)
    stmt = (
        insert(CategoryBudget)
        .values(
            user_id=current_user.id,
            category=clean_cat,
            month=month,
            monthly_limit=monthly_limit,
        )
        .on_conflict_do_update(
            index_elements=[CategoryBudget.user_id, CategoryBudget.category, CategoryBudget.month],
            set_={"monthly_limit": monthly_limit},
        )
    )
    await db.execute(stmt)
    await db.commit()

    context = await _load_dashboard_context(db=db, user=current_user, month=month)
    return templates.TemplateResponse(request, "partials/dashboard_content.html", context)


@router.delete("/expenses/{expense_id}", response_class=HTMLResponse)
async def htmx_delete_expense(
    request: Request,
    expense_id: int,
    current_user: CurrentUser,
    db: DbSession,
    month: Annotated[str, Query()],
) -> HTMLResponse:
    result = await db.execute(
        select(Expense).where(Expense.id == expense_id, Expense.user_id == current_user.id)
    )
    expense = result.scalar_one_or_none()
    if expense:
        await db.delete(expense)
        await db.commit()

    context = await _load_dashboard_context(db=db, user=current_user, month=month)
    return templates.TemplateResponse(request, "partials/dashboard_content.html", context)