from typing import Any


def gerar_resumo(
    analytics: dict[str, Any],
) -> dict[str, Any]:
    ranking_casas = analytics.get(
        "ranking_casas",
        [],
    )

    ranking_mercados = analytics.get(
        "ranking_mercados",
        [],
    )

    return {
        "melhor_casa": (
            ranking_casas[0]
            if ranking_casas
            else None
        ),
        "mercado_principal": (
            ranking_mercados[0]
            if ranking_mercados
            else None
        ),
        "total_surebets": analytics.get(
            "total_surebets",
            0,
        ),
        "lucro_medio": round(
            analytics.get(
                "lucro_medio",
                0,
            ),
            2,
        ),
    }