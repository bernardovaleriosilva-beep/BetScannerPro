from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.api.dashboard import router as dashboard_router
from app.api.jogos import router as jogos_router
from app.api.surebets import router as surebets_router
from app.services.analytics_service import obter_analytics
from database.database import get_db


app = FastAPI(
    title="BetScanner Pro",
    description=(
        "API para monitoramento de odds, "
        "detecção de surebets e estatísticas."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)
app.include_router(jogos_router)
app.include_router(surebets_router)


@app.get("/")
def raiz() -> dict:
    return {
        "status": "online",
        "sistema": "BetScanner Pro",
        "versao": "1.0.0",
    }


@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
    }


@app.get("/api/analytics")
def analytics(
    db: Session = Depends(get_db),
) -> dict:
    return obter_analytics(db)