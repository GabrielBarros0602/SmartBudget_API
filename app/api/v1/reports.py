"""Summaries of the signed-in user's transactions."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import Transactions
from app.schemas.common import Month
from app.schemas.reports import MonthlyReportRead
from app.services.transactions import MonthlyReport

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/monthly", response_model=MonthlyReportRead, summary="What a month added up to")
def monthly_report(month: Annotated[Month, Query()], transactions: Transactions) -> MonthlyReport:
    return transactions.monthly_report(month)
