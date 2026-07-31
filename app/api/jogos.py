from fastapi import APIRouter, Depends, Query
from sqlalchemy import distinct, func
from sqlalchemy.orm import Session

from app.models.jogo import Jogo
from app.models.odd import Odd
from app.models.surebet import Surebet
from database.database import get_db


router = APIRouter(
    prefix="/api/jogos",
    tags=["Jogos"],
)


@router.get("")
def listar_jogos(
    somente_ativos: bool = Query(
        default=True,
        description="Retorna apenas jogos ativos.",
    ),
    limite: int = Query(
        default=100,
        ge=1,
        le=500,
        description="Quantidade máxima de jogos retornados.",
    ),
    banco: Session = Depends(get_db),
) -> list[dict]:
    """
    Lista os jogos com resumo de odds, casas e surebets ativas.
    """

    consulta = (
        banco.query(
            Jogo.id.label("id"),
            Jogo.evento_id.label("evento_id"),
            Jogo.esporte.label("esporte"),
            Jogo.mandante.label("mandante"),
            Jogo.visitante.label("visitante"),
            Jogo.inicio.label("inicio"),
            Jogo.status.label("status"),
            Jogo.ativo.label("ativo"),
            func.count(
                distinct(Odd.id)
            ).label("quantidade_odds"),
            func.count(
                distinct(Odd.bookmaker_fonte_id)
            ).label("quantidade_casas"),
            func.max(
                Odd.ultima_atualizacao
            ).label("ultima_atualizacao"),
        )
        .outerjoin(
            Odd,
            Odd.jogo_id == Jogo.id,
        )
        .group_by(
            Jogo.id,
            Jogo.evento_id,
            Jogo.esporte,
            Jogo.mandante,
            Jogo.visitante,
            Jogo.inicio,
            Jogo.status,
            Jogo.ativo,
        )
    )

    if somente_ativos:
        consulta = consulta.filter(
            Jogo.ativo.is_(True)
        )

    jogos = (
        consulta
        .order_by(Jogo.inicio.asc())
        .limit(limite)
        .all()
    )

    ids_jogos = [
        jogo.id
        for jogo in jogos
    ]

    surebets_por_jogo: dict[int, dict] = {}

    if ids_jogos:
        surebets_ativas = (
            banco.query(Surebet)
            .filter(
                Surebet.jogo_id.in_(ids_jogos),
                Surebet.ativa.is_(True),
            )
            .order_by(
                Surebet.jogo_id.asc(),
                Surebet.lucro_percentual.desc(),
            )
            .all()
        )

        for surebet in surebets_ativas:
            if surebet.jogo_id not in surebets_por_jogo:
                surebets_por_jogo[surebet.jogo_id] = {
                    "surebet_ativa": True,
                    "surebet_id": surebet.id,
                    "mercado": surebet.mercado,
                    "lucro_percentual": (
                        surebet.lucro_percentual
                    ),
                    "retorno_garantido": (
                        surebet.retorno_garantido
                    ),
                }

    resultado: list[dict] = []

    for jogo in jogos:
        dados_surebet = surebets_por_jogo.get(
            jogo.id,
            {
                "surebet_ativa": False,
                "surebet_id": None,
                "mercado": None,
                "lucro_percentual": None,
                "retorno_garantido": None,
            },
        )

        resultado.append(
            {
                "id": jogo.id,
                "evento_id": jogo.evento_id,
                "esporte": jogo.esporte,
                "mandante": jogo.mandante,
                "visitante": jogo.visitante,
                "jogo": (
                    f"{jogo.mandante} x {jogo.visitante}"
                ),
                "inicio": jogo.inicio,
                "status": jogo.status,
                "ativo": jogo.ativo,
                "quantidade_odds": jogo.quantidade_odds,
                "quantidade_casas": jogo.quantidade_casas,
                "ultima_atualizacao": (
                    jogo.ultima_atualizacao
                ),
                **dados_surebet,
            }
        )

    return resultado