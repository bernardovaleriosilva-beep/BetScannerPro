from typing import Any

from app.providers.the_odds_api import (
    MARKETS,
    REGIONS,
    SPORT,
    obter_dados_api,
)
from app.scanner.calculator import calcular_surebet
from app.scanner.formatter import formatar_jogo
from app.services.intelligence_service import (
    enriquecer_surebet,
    gerar_resumo_inteligente,
)


def buscar_jogos() -> list[dict[str, Any]]:
    """
    Busca e formata os jogos disponíveis na API.
    """

    jogos_api = obter_dados_api()

    return [
        formatar_jogo(jogo)
        for jogo in jogos_api
    ]


def buscar_surebets(
    banca_total: float = 100.0,
    lucro_minimo: float = 0.0,
) -> list[dict[str, Any]]:
    """
    Busca as oportunidades de surebet e adiciona
    os indicadores do Intelligence Engine.
    """

    if banca_total <= 0:
        raise ValueError(
            "A banca deve ser maior que zero."
        )

    jogos_api = obter_dados_api()

    surebets: list[dict[str, Any]] = []

    for jogo in jogos_api:
        oportunidade = calcular_surebet(
            jogo=jogo,
            banca_total=banca_total,
            lucro_minimo=lucro_minimo,
        )

        if oportunidade is None:
            continue

        surebets.append(
            enriquecer_surebet(
                oportunidade,
            )
        )

    surebets.sort(
        key=lambda item: float(
            item.get(
                "lucro_percentual",
                0,
            )
            or 0
        ),
        reverse=True,
    )

    return surebets


def buscar_dashboard(
    banca_total: float = 100.0,
    lucro_minimo: float = 0.0,
) -> dict[str, Any]:
    """
    Monta o dashboard com jogos, surebets e
    indicadores consolidados de inteligência.
    """

    if banca_total <= 0:
        raise ValueError(
            "A banca deve ser maior que zero."
        )

    jogos_api = obter_dados_api()

    jogos = [
        formatar_jogo(jogo)
        for jogo in jogos_api
    ]

    surebets: list[dict[str, Any]] = []

    for jogo in jogos_api:
        oportunidade = calcular_surebet(
            jogo=jogo,
            banca_total=banca_total,
            lucro_minimo=lucro_minimo,
        )

        if oportunidade is None:
            continue

        surebets.append(
            enriquecer_surebet(
                oportunidade,
            )
        )

    surebets.sort(
        key=lambda item: float(
            item.get(
                "lucro_percentual",
                0,
            )
            or 0
        ),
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
        "jogos": jogos,
        "surebets": surebets,
        "melhor_surebet": melhor_surebet,
        "total_jogos": len(jogos),
        "total_surebets": len(surebets),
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
            "esporte": SPORT,
            "regioes": REGIONS,
            "mercados": MARKETS,
            "banca": round(
                banca_total,
                2,
            ),
            "lucro_minimo": round(
                lucro_minimo,
                2,
            ),
        },
    }