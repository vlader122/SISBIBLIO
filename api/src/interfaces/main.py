"""Punto de entrada de la API (capa interfaces)."""
from fastapi import FastAPI

from src.interfaces.error_handlers import register_error_handlers
from src.interfaces.routers import catalog, loans, reports, reservations, users


def create_app() -> FastAPI:
    app = FastAPI(title="SISBIBLIO API", version="0.1.0")
    register_error_handlers(app)

    app.include_router(users.router, prefix="/api")
    app.include_router(catalog.router)
    app.include_router(loans.router)
    app.include_router(reservations.router)
    app.include_router(reports.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
