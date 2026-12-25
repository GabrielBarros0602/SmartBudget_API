"""Aggregates every v1 router behind a single prefix.

Domain routers (transactions, categories, budgets, ...) get included here as
they are built, so `main.py` only ever wires one v1 entry point.
"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.budgets import router as budgets_router
from app.api.v1.categories import router as categories_router
from app.api.v1.reports import router as reports_router
from app.api.v1.transactions import router as transactions_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(categories_router)
api_router.include_router(transactions_router)
api_router.include_router(reports_router)
api_router.include_router(budgets_router)
