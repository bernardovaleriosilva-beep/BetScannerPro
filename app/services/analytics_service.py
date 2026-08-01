from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.models.jogo import Jogo
from app.models.odd import Odd
from app.models.surebet import Surebet
from app.services.intelligence import (
    gerar_insights,
    gerar_resumo,
    ranking_casas,
    ranking_mercados,
)


def serializar_surebet(
    surebet: Surebet,
) -> dict[str, Any]:
    return {
        "id": surebet.id,
        "jogo_id": surebet.jogo_id,
        "mercado": surebet.mercado,
        "lucro_percentual": surebet.lucro_percentual,
        "investimento_total": surebet.investimento_total,
        "retorno_garantido": surebet.retorno_garantido,
        "snapshot": surebet.snapshot or [],
        "ativa": surebet.ativa,
    }


def calcular_lucro_medio(
    surebets: list[dict[str, Any]],
) -> float:
    if not surebets:
        return 0.0

    total = sum(
        float(surebet.get("lucro_percentual", 0))
        for surebet in surebets
    )

    return round(total / len(surebets), 2)


def obter_analytics(
    db: Session,
) -> dict[str, Any]:
    total_jogos = db.query(Jogo).count()
    total_odds = db.query(Odd).count()

    odds = db.query(Odd).all()

    surebets_model = (
        db.query(Surebet)
        .filter(Surebet.ativa.is_(True))
        .all()
    )

    surebets = [
        serializar_surebet(surebet)
        for surebet in surebets_model
    ]

    contador_mercados_odds: Counter[str] = Counter()
    contador_casas_odds: Counter[str] = Counter()

    for odd in odds:
        if odd.mercado:
            contador_mercados_odds[odd.mercado] += 1

        if odd.casa:
            contador_casas_odds[odd.casa] += 1

    mercados = [
        {
            "nome": nome,
            "quantidade": quantidade,
        }
        for nome, quantidade
        in contador_mercados_odds.most_common()
    ]

    casas = [
        {
            "nome": nome,
            "quantidade": quantidade,
        }
        for nome, quantidade
        in contador_casas_odds.most_common(10)
    ]

    analytics_inteligencia = {
        "ranking_casas": ranking_casas(surebets),
        "ranking_mercados": ranking_mercados(surebets),
        "total_surebets": len(surebets),
        "lucro_medio": calcular_lucro_medio(surebets),
    }

    insights = gerar_insights(
        analytics_inteligencia,
    )

    summary = gerar_resumo(
        analytics_inteligencia,
    )

    return {
        "resumo": {
            "jogos": total_jogos,
            "odds": total_odds,
            "mercados": len(contador_mercados_odds),
            "casas": len(contador_casas_odds),
            "surebets_ativas": len(surebets),
        },
        "mercados": mercados,
        "casas": casas,
        "ranking_casas": (
            analytics_inteligencia["ranking_casas"]
        ),
        "ranking_mercados": (
            analytics_inteligencia["ranking_mercados"]
        ),
        "lucro_medio": (
            analytics_inteligencia["lucro_medio"]
        ),
        "insights": insights,
        "summary": summary,
    }