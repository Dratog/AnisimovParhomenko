"""Точка входа сервиса заказов.

Запуск вручную:
    uvicorn orders.main:app --reload --port 8002
"""

from importlib.metadata import version

from fastapi import FastAPI
from pydantic import BaseModel

from orders.api import router
from orders.config import settings

APP_VERSION = version("orders")

app = FastAPI(
    title="Сервис заказов",
    description="Сервис заказов с проверкой клиента и наблюдаемой версией выпуска.",
    version=APP_VERSION,
)

app.include_router(router)


class HealthRead(BaseModel):
    status: str
    service: str
    version: str


@app.get("/health", response_model=HealthRead, tags=["Служебное"], summary="Жив ли сервис")
def health() -> HealthRead:
    return HealthRead(status="ok", service=settings.service_name, version=APP_VERSION)
