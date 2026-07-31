from typing import Any

from app.providers.the_odds_api import (
    MARKETS,
    REGIONS,
    SPORT,
    obter_dados_api,
)
from app.scanner.calculator import calcular_surebet
from app.scanner.formatter import formatar_jogo


def buscar_jogos() -> list[dict[str, Any]]:
    jogos_api = obter_dados_api()

    return [
        formatar_jogo(jogo)
        for jogo in jogos_api
    ]


def buscar_surebets(
    banca_total: float = 100.0,
    lucro_minimo: float = 0.0,
) -> list[dict[str, Any]]:
    if banca_total <= 0:
        raise ValueError("A banca deve ser maior que zero.")

    jogos_api = obter_dados_api()
    surebets = []

    for jogo in jogos_api:
        oportunidade = calcular_surebet(
            jogo=jogo,
            banca_total=banca_total,
            lucro_minimo=lucro_minimo,
        )

        if oportunidade is not None:
            surebets.append(oportunidade)

    surebets.sort(
        key=lambda item: item["lucro_percentual"],
        reverse=True,
    )

    return surebets


def buscar_dashboard(
    banca_total: float = 100.0,
    lucro_minimo: float = 0.0,
) -> dict[str, Any]:
    if banca_total <= 0:
        raise ValueError("A banca deve ser maior que zero.")

    jogos_api = obter_dados_api()
    jogos = [formatar_jogo(jogo) for jogo in jogos_api]
    surebets = []

    for jogo in jogos_api:
        oportunidade = calcular_surebet(
            jogo=jogo,
            banca_total=banca_total,
            lucro_minimo=lucro_minimo,
        )

        if oportunidade is not None:
            surebets.append(oportunidade)

    surebets.sort(
        key=lambda item: item["lucro_percentual"],
        reverse=True,
    )

    return {
        "jogos": jogos,
        "surebets": surebets,
        "total_jogos": len(jogos),
        "total_surebets": len(surebets),
        "configuracao": {
            "esporte": SPORT,
            "regioes": REGIONS,
            "mercados": MARKETS,
            "banca": round(banca_total, 2),
            "lucro_minimo": round(lucro_minimo, 2),
        },
    }
