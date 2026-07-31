from fastapi import (
    Depends,
    FastAPI,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.api.dashboard import router as dashboard_router
from app.api.jogos import router as jogos_router
from app.api.surebets import router as surebets_router
from app.services.analytics_service import obter_analytics
from app.services.websocket_manager import websocket_manager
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
        "websocket_conexoes": len(
            websocket_manager.conexoes_ativas
        ),
    }


@app.get("/api/analytics")
def analytics(
    db: Session = Depends(get_db),
) -> dict:
    return obter_analytics(db)


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
) -> None:
    await websocket_manager.conectar(websocket)

    try:
        await websocket_manager.enviar_para_conexao(
            websocket=websocket,
            dados={
                "tipo": "conexao",
                "status": "conectado",
                "mensagem": (
                    "Conectado ao WebSocket "
                    "do BetScanner Pro."
                ),
            },
        )

        while True:
            mensagem = await websocket.receive_text()

            await websocket_manager.enviar_para_conexao(
                websocket=websocket,
                dados={
                    "tipo": "resposta",
                    "mensagem_recebida": mensagem,
                },
            )

    except WebSocketDisconnect:
        websocket_manager.desconectar(websocket)

    except Exception:
        websocket_manager.desconectar(websocket)
        raise