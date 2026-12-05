# app/routers/budgets.py
from typing import Annotated
from fastapi import APIRouter, Query
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.deps import CurrentUser, DbSession
from app.models import CategoryBudget, MONTH_PATTERN
from app.schemas import BudgetRead, BudgetUpsert

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.put("", response_model=BudgetRead)
async def upsert_budget(
    payload: BudgetUpsert,
    current_user: CurrentUser,
    db: DbSession,
) -> CategoryBudget:
    stmt = (
        insert(CategoryBudget)
        .values(
            user_id=current_user.id,
            category=payload.category,
            month=payload.month,
            monthly_limit=payload.monthly_limit,
        )
        .on_conflict_do_update(
            index_elements=[CategoryBudget.user_id, CategoryBudget.category, CategoryBudget.month],
            set_={"monthly_limit": payload.monthly_limit},
        )
        .returning(CategoryBudget)
    )
    result = await db.execute(stmt)
    await db.commit()
    return result.scalar_one()


@router.get("", response_model=list[BudgetRead])
async def list_budgets(
    current_user: CurrentUser,
    db: DbSession,
    month: Annotated[str | None, Query(pattern=MONTH_PATTERN)] = None,
) -> list[CategoryBudget]:
    stmt = select(CategoryBudget).where(CategoryBudget.user_id == current_user.id)
    if month is not None:
        stmt = stmt.where(CategoryBudget.month == month)
    stmt = stmt.order_by(CategoryBudget.month.desc(), CategoryBudget.category.asc())
    result = await db.execute(stmt)
    return list(result.scalars().all())