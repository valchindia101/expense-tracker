# app/routers/summaries.py
from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Annotated
from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from app.deps import CurrentUser, DbSession
from app.models import CategoryBudget, Expense, MONTH_PATTERN

router = APIRouter(prefix="/summaries", tags=["summaries"])


class CategorySummaryItem(BaseModel):
    category: str
    budget_limit: Decimal | None
    spent_amount: Decimal
    remaining_amount: Decimal | None
    utilization_pct: Decimal | None
    over_budget: bool


class MonthlySummaryResponse(BaseModel):
    month: str
    total_budget: Decimal
    total_spent: Decimal
    total_remaining: Decimal
    categories: list[CategorySummaryItem]


def _month_bounds(month_str: str) -> tuple[date, date]:
    year, month = map(int, month_str.split("-"))
    last_day = monthrange(year, month)[1]
    start = date(year, month, 1)
    if month == 12:
        next_start = date(year + 1, 1, 1)
    else:
        next_start = date(year, month + 1, 1)
    assert start <= date(year, month, last_day)
    return start, next_start


@router.get("/monthly", response_model=MonthlySummaryResponse)
async def get_monthly_summary(
    current_user: CurrentUser,
    db: DbSession,
    month: Annotated[str, Query(pattern=MONTH_PATTERN)],
) -> MonthlySummaryResponse:
    month_start, next_month_start = _month_bounds(month)

    budgets_stmt = (
        select(CategoryBudget)
        .where(
            CategoryBudget.user_id == current_user.id,
            CategoryBudget.month == month,
        )
        .order_by(CategoryBudget.category.asc())
    )
    budgets_rows = (await db.execute(budgets_stmt)).scalars().all()
    budgets_by_cat: dict[str, Decimal] = {
        b.category: Decimal(b.monthly_limit) for b in budgets_rows
    }

    spend_stmt = (
        select(
            Expense.category,
            func.coalesce(func.sum(Expense.amount), Decimal("0.00")).label("spent"),
        )
        .where(
            Expense.user_id == current_user.id,
            Expense.spent_at >= month_start,
            Expense.spent_at < next_month_start,
        )
        .group_by(Expense.category)
    )
    spend_rows = (await db.execute(spend_stmt)).all()
    spent_by_cat: dict[str, Decimal] = {
        row.category: Decimal(row.spent) for row in spend_rows
    }

    all_categories = sorted(set(budgets_by_cat.keys()) | set(spent_by_cat.keys()))

    items: list[CategorySummaryItem] = []
    total_budget = Decimal("0.00")
    total_spent = Decimal("0.00")

    for cat in all_categories:
        budget_limit = budgets_by_cat.get(cat)
        spent_amount = spent_by_cat.get(cat, Decimal("0.00"))
        total_spent += spent_amount

        if budget_limit is not None:
            total_budget += budget_limit
            remaining = budget_limit - spent_amount
            over_budget = spent_amount > budget_limit
            utilization_pct = (
                (spent_amount / budget_limit * Decimal("100")).quantize(Decimal("0.01"))
                if budget_limit > 0
                else None
            )
        else:
            remaining = None
            over_budget = False
            utilization_pct = None

        items.append(
            CategorySummaryItem(
                category=cat,
                budget_limit=budget_limit,
                spent_amount=spent_amount,
                remaining_amount=remaining,
                utilization_pct=utilization_pct,
                over_budget=over_budget,
            )
        )

    return MonthlySummaryResponse(
        month=month,
        total_budget=total_budget,
        total_spent=total_spent,
        total_remaining=total_budget - total_spent,
        categories=items,
    )