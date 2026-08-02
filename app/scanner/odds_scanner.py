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


def normalizar_numero(
    valor: Any,
) -> float:
    """
    Converte valores numéricos de forma segura.

    Retorna zero quando o valor for inválido.
    """

    try:
        numero = float(
            valor or 0,
        )
    except (
        TypeError,
        ValueError,
    ):
        return 0.0

    return numero


def obter_chave_ordenacao(
    surebet: dict[str, Any],
) -> tuple[float, float, float]:
    """
    Define a prioridade de ordenação das surebets.

    Ordem:

    1. Opportunity Intelligence Score;
    2. Opportunity Score;
    3. Lucro percentual.
    """

    intelligence_score = normalizar_numero(
        surebet.get(
            "opportunity_intelligence_score",
            0,
        ),
    )

    opportunity_score = normalizar_numero(
        surebet.get(
            "opportunity_score",
            0,
        ),
    )

    lucro_percentual = normalizar_numero(
        surebet.get(
            "lucro_percentual",
            0,
        ),
    )

    return (
        intelligence_score,
        opportunity_score,
        lucro_percentual,
    )


def ordenar_surebets(
    surebets: list[dict[str, Any]],
) -> None:
    """
    Ordena a lista de surebets do maior
    índice de inteligência para o menor.

    A ordenação ocorre na própria lista.
    """

    surebets.sort(
        key=obter_chave_ordenacao,
        reverse=True,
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
    Busca as oportunidades de surebet, adiciona
    os indicadores do Intelligence Engine e
    ordena pela prioridade inteligente.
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

        oportunidade_enriquecida = (
            enriquecer_surebet(
                oportunidade,
            )
        )

        surebets.append(
            oportunidade_enriquecida,
        )

    ordenar_surebets(
        surebets,
    )

    return surebets


def buscar_dashboard(
    banca_total: float = 100.0,
    lucro_minimo: float = 0.0,
) -> dict[str, Any]:
    """
    Monta o dashboard com jogos, surebets e
    indicadores consolidados de inteligência.

    As surebets são ordenadas por:

    1. Opportunity Intelligence Score;
    2. Opportunity Score;
    3. Lucro percentual.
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

        oportunidade_enriquecida = (
            enriquecer_surebet(
                oportunidade,
            )
        )

        surebets.append(
            oportunidade_enriquecida,
        )

    ordenar_surebets(
        surebets,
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
            "ordenacao": [
                "opportunity_intelligence_score",
                "opportunity_score",
                "lucro_percentual",
            ],
        },
    }