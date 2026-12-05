# app/schemas.py
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from app.models import MONTH_PATTERN

Money = Annotated[Decimal, Field(gt=Decimal("0.00"), max_digits=12, decimal_places=2)]
MonthStr = Annotated[str, Field(pattern=MONTH_PATTERN)]


def normalize_category(value: str) -> str:
    cleaned = " ".join(value.strip().lower().split())
    if not cleaned:
        raise ValueError("category must not be blank")
    return cleaned


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BudgetUpsert(BaseModel):
    category: str = Field(min_length=1, max_length=64)
    month: MonthStr
    monthly_limit: Money

    @field_validator("category")
    @classmethod
    def clean_category(cls, v: str) -> str:
        return normalize_category(v)


class BudgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    month: str
    monthly_limit: Decimal


class ExpenseCreate(BaseModel):
    category: str = Field(min_length=1, max_length=64)
    amount: Money
    spent_at: date
    note: str | None = Field(default=None, max_length=255)

    @field_validator("category")
    @classmethod
    def clean_category(cls, v: str) -> str:
        return normalize_category(v)


class ExpenseUpdate(BaseModel):
    category: str | None = Field(default=None, min_length=1, max_length=64)
    amount: Money | None = None
    spent_at: date | None = None
    note: str | None = Field(default=None, max_length=255)

    @field_validator("category")
    @classmethod
    def clean_category(cls, v: str | None) -> str | None:
        return normalize_category(v) if v is not None else None


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    amount: Decimal
    spent_at: date
    note: str | None
    created_at: datetime