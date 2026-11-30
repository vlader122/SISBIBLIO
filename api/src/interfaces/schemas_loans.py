"""Schemas de préstamos (capa interfaces)."""
from datetime import datetime

from pydantic import BaseModel


class LoanCreate(BaseModel):
    copy_id: int
    user_id: int


class LoanOut(BaseModel):
    id: int
    copy_id: int
    user_id: int
    loaned_at: datetime
    due_at: datetime
    returned_at: datetime | None
    renewals_count: int
