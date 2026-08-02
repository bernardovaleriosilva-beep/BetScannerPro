from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.bookmaker_fonte import BookmakerFonte
from app.models.jogo import Jogo
from app.models.odd import Odd
from app.models.surebet import Surebet
from app.services.intelligence_service import (
    enriquecer_surebet,
    gerar_resumo_inteligente,
)
from database.database import get_db


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
)


def normalizar_numero(
    valor: Any,
) -> float:
    """
    Converte um valor em número de forma segura.
    """

    try:
        return float(valor or 0)
    except (
        TypeError,
        ValueError,
    ):
        return 0.0


def serializar_jogo(
    jogo: Jogo,
) -> dict[str, Any]:
    """
    Converte um registro de jogo em dicionário.
    """

    return {
        "id": jogo.id,
        "evento_id": jogo.evento_id,
        "esporte": jogo.esporte,
        "mandante": jogo.mandante,
        "visitante": jogo.visitante,
        "inicio": jogo.inicio,
        "status": jogo.status,
        "ativo": jogo.ativo,
    }


def serializar_surebet(
    surebet: Surebet,
) -> dict[str, Any]:
    """
    Converte uma surebet do banco em dicionário
    compatível com o Intelligence Engine.
    """

    lucro_estimado = (
        normalizar_numero(
            surebet.retorno_garantido,
        )
        - normalizar_numero(
            surebet.investimento_total,
        )
    )

    return {
        "id": surebet.id,
        "jogo_id": surebet.jogo_id,
        "mercado": surebet.mercado,
        "soma_probabilidades": normalizar_numero(
            surebet.soma_probabilidades,
        ),
        "lucro_percentual": normalizar_numero(
            surebet.lucro_percentual,
        ),
        "investimento_total": normalizar_numero(
            surebet.investimento_total,
        ),
        "retorno_garantido": normalizar_numero(
            surebet.retorno_garantido,
        ),
        "lucro_estimado": round(
            lucro_estimado,
            2,
        ),
        "snapshot": (
            surebet.snapshot
            if isinstance(
                surebet.snapshot,
                list,
            )
            else []
        ),
        "ativa": bool(
            surebet.ativa,
        ),
        "criada_em": surebet.criada_em,
        "atualizada_em": surebet.atualizada_em,
    }


def obter_chave_ordenacao(
    surebet: dict[str, Any],
) -> tuple[float, float, float]:
    """
    Ordena pelas métricas mais relevantes:

    1. Intelligence Score;
    2. Opportunity Score;
    3. Lucro percentual.
    """

    return (
        normalizar_numero(
            surebet.get(
                "opportunity_intelligence_score",
                0,
            ),
        ),
        normalizar_numero(
            surebet.get(
                "opportunity_score",
                0,
            ),
        ),
        normalizar_numero(
            surebet.get(
                "lucro_percentual",
                0,
            ),
        ),
    )


@router.get("")
def obter_dashboard(
    banco: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Retorna o dashboard unificado do BetScanner Pro.

    A resposta preserva os contadores usados pelo
    frontend e também inclui jogos, surebets e
    indicadores completos de inteligência.
    """

    quantidade_jogos = (
        banco.query(
            func.count(Jogo.id),
        )
        .scalar()
        or 0
    )

    quantidade_odds = (
        banco.query(
            func.count(Odd.id),
        )
        .scalar()
        or 0
    )

    quantidade_surebets_ativas = (
        banco.query(
            func.count(Surebet.id),
        )
        .filter(
            Surebet.ativa.is_(True),
        )
        .scalar()
        or 0
    )

    quantidade_fontes_aprovadas = (
        banco.query(
            func.count(
                BookmakerFonte.id,
            ),
        )
        .filter(
            BookmakerFonte.ativa.is_(True),
            BookmakerFonte
            .aceita_comparacao_br
            .is_(True),
        )
        .scalar()
        or 0
    )

    ultima_atualizacao_surebet = (
        banco.query(
            func.max(
                Surebet.atualizada_em,
            ),
        )
        .scalar()
    )

    ultima_atualizacao_odd = (
        banco.query(
            func.max(
                Odd.ultima_atualizacao,
            ),
        )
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

    jogos_banco = (
        banco.query(Jogo)
        .filter(
            Jogo.ativo.is_(True),
        )
        .order_by(
            Jogo.inicio.asc(),
            Jogo.id.asc(),
        )
        .all()
    )

    surebets_banco = (
        banco.query(Surebet)
        .filter(
            Surebet.ativa.is_(True),
        )
        .order_by(
            Surebet.atualizada_em.desc(),
            Surebet.id.desc(),
        )
        .all()
    )

    jogos_lista = [
        serializar_jogo(jogo)
        for jogo in jogos_banco
    ]

    surebets_brutas = [
        serializar_surebet(surebet)
        for surebet in surebets_banco
    ]

    surebets = [
        enriquecer_surebet(surebet)
        for surebet in surebets_brutas
    ]

    surebets.sort(
        key=obter_chave_ordenacao,
        reverse=True,
    )

    intelligence = gerar_resumo_inteligente(
        surebets,
    )

    melhor_surebet = (
        surebets[0]
        if surebets
        else None
    )

    return {
        # Contadores preservados para compatibilidade.
        "jogos": int(
            quantidade_jogos,
        ),
        "odds": int(
            quantidade_odds,
        ),
        "surebets_ativas": int(
            quantidade_surebets_ativas,
        ),
        "fontes_aprovadas": int(
            quantidade_fontes_aprovadas,
        ),
        "ultima_atualizacao": (
            ultima_atualizacao
        ),

        # Dados detalhados do dashboard unificado.
        "jogos_lista": jogos_lista,
        "surebets": surebets,
        "melhor_surebet": melhor_surebet,
        "total_jogos": len(
            jogos_lista,
        ),
        "total_surebets": len(
            surebets,
        ),

        # Intelligence Engine.
        "analytics": intelligence,
        "summary": intelligence.get(
            "summary",
            {},
        ),
        "insights": intelligence.get(
            "insights",
            [],
        ),
        "scanner_status": intelligence.get(
            "scanner_status",
            "Sem dados",
        ),

        "configuracao": {
            "origem": "postgresql",
            "ordenacao": [
                "opportunity_intelligence_score",
                "opportunity_score",
                "lucro_percentual",
            ],
        },
    }