from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.bookmaker_fonte import BookmakerFonte
from app.models.jogo import Jogo
from app.models.odd import Odd
from app.models.surebet import Surebet
from database.database import get_db


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
)


@router.get("")
def obter_dashboard(
    banco: Session = Depends(get_db),
) -> dict:
    """
    Retorna um resumo geral do BetScanner Pro.
    """

    quantidade_jogos = (
        banco.query(func.count(Jogo.id))
        .scalar()
        or 0
    )

    quantidade_odds = (
        banco.query(func.count(Odd.id))
        .scalar()
        or 0
    )

    quantidade_surebets_ativas = (
        banco.query(func.count(Surebet.id))
        .filter(Surebet.ativa.is_(True))
        .scalar()
        or 0
    )

    quantidade_fontes_aprovadas = (
        banco.query(func.count(BookmakerFonte.id))
        .filter(
            BookmakerFonte.ativa.is_(True),
            BookmakerFonte.aceita_comparacao_br.is_(True),
        )
        .scalar()
        or 0
    )

    ultima_atualizacao_surebet = (
        banco.query(func.max(Surebet.atualizada_em))
        .scalar()
    )

    ultima_atualizacao_odd = (
        banco.query(func.max(Odd.ultima_atualizacao))
        .scalar()
    )

    datas_disponiveis = [
        data
        for data in (
            ultima_atualizacao_surebet,
            ultima_atualizacao_odd,
        )
        if data is not None
    ]

    ultima_atualizacao: datetime | None = (
        max(datas_disponiveis)
        if datas_disponiveis
        else None
    )

    return {
        "jogos": quantidade_jogos,
        "odds": quantidade_odds,
        "surebets_ativas": quantidade_surebets_ativas,
        "fontes_aprovadas": quantidade_fontes_aprovadas,
        "ultima_atualizacao": ultima_atualizacao,
    }