"""Schemas de reportes (capa interfaces)."""
from datetime import datetime

from pydantic import BaseModel


class ActiveLoanOut(BaseModel):
    loan_id: int
    copy_id: int
    inventory_code: str
    work_id: int
    work_title: str
    user_id: int
    user_name: str
    loaned_at: datetime
    due_at: datetime
    overdue: bool


class DueDatesOut(BaseModel):
    overdue: list[ActiveLoanOut]
    upcoming: list[ActiveLoanOut]


class MostLoanedOut(BaseModel):
    work_id: int
    title: str
    author: str
    loan_count: int


class OverdueUserOut(BaseModel):
    user_id: int
    name: str
    email: str
    overdue_count: int


def active_loan_out(row) -> ActiveLoanOut:
    return ActiveLoanOut(
        loan_id=row.loan_id,
        copy_id=row.copy_id,
        inventory_code=row.inventory_code,
        work_id=row.work_id,
        work_title=row.work_title,
        user_id=row.user_id,
        user_name=row.user_name,
        loaned_at=row.loaned_at,
        due_at=row.due_at,
        overdue=row.overdue,
    )
