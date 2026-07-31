from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.scanner.odds_scanner import buscar_dashboard, buscar_jogos, buscar_surebets

app = FastAPI(
    title="BetScanner Pro",
    version="0.3.0",
    description="API para monitoramento de jogos e identificação de surebets.",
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


@app.get("/")
def inicio():
    return {
        "status": "online",
        "sistema": "BetScanner Pro",
        "versao": "0.3.0",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/jogos")
def listar_jogos():
    try:
        return buscar_jogos()
    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro)) from erro


@app.get("/api/surebets")
def listar_surebets(
    banca: float = Query(default=100.0, gt=0),
    lucro_minimo: float = Query(default=0.0, ge=0),
):
    try:
        return buscar_surebets(
            banca_total=banca,
            lucro_minimo=lucro_minimo,
        )
    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro)) from erro


@app.get("/api/dashboard")
def dashboard(
    banca: float = Query(default=100.0, gt=0),
    lucro_minimo: float = Query(default=0.0, ge=0),
):
    try:
        return buscar_dashboard(
            banca_total=banca,
            lucro_minimo=lucro_minimo,
        )
    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro)) from erro
