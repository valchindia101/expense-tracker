# app/routers/expenses.py
from datetime import date
from decimal import Decimal
from typing import Annotated
from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import select
from app.deps import CurrentUser, DbSession
from app.models import Expense
from app.schemas import ExpenseCreate, ExpenseRead, ExpenseUpdate, normalize_category

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
async def create_expense(
    payload: ExpenseCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> Expense:
    expense = Expense(
        user_id=current_user.id,
        category=payload.category,
        amount=payload.amount,
        spent_at=payload.spent_at,
        note=payload.note,
    )
    db.add(expense)
    await db.commit()
    await db.refresh(expense)
    return expense


@router.get("", response_model=list[ExpenseRead])
async def list_expenses(
    current_user: CurrentUser,
    db: DbSession,
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    min_amount: Annotated[Decimal | None, Query(gt=0)] = None,
    max_amount: Annotated[Decimal | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Expense]:
    stmt = select(Expense).where(Expense.user_id == current_user.id)

    if category is not None:
        stmt = stmt.where(Expense.category == normalize_category(category))
    if start_date is not None:
        stmt = stmt.where(Expense.spent_at >= start_date)
    if end_date is not None:
        stmt = stmt.where(Expense.spent_at <= end_date)
    if min_amount is not None:
        stmt = stmt.where(Expense.amount >= min_amount)
    if max_amount is not None:
        stmt = stmt.where(Expense.amount <= max_amount)

    stmt = stmt.order_by(Expense.spent_at.desc(), Expense.id.desc()).limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.patch("/{expense_id}", response_model=ExpenseRead)
async def update_expense(
    expense_id: int,
    payload: ExpenseUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> Expense:
    result = await db.execute(
        select(Expense).where(Expense.id == expense_id, Expense.user_id == current_user.id)
    )
    expense = result.scalar_one_or_none()
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(expense, field, value)

    await db.commit()
    await db.refresh(expense)
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(
    expense_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    result = await db.execute(
        select(Expense).where(Expense.id == expense_id, Expense.user_id == current_user.id)
    )
    expense = result.scalar_one_or_none()
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")

    await db.delete(expense)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)