from typing import Any


def gerar_insights(
    analytics: dict[str, Any],
) -> list[str]:
    insights = []

    mercados = analytics.get(
        "ranking_mercados",
        [],
    )

    if mercados:
        principal = mercados[0]
        quantidade = principal["quantidade"]

        palavra_oportunidade = (
            "oportunidade"
            if quantidade == 1
            else "oportunidades"
        )

        insights.append(
            f"O mercado {principal['mercado']} "
            f"lidera com {quantidade} "
            f"{palavra_oportunidade}."
        )

    casas = analytics.get(
        "ranking_casas",
        [],
    )

    if casas:
        lider = casas[0]
        quantidade = lider["quantidade"]

        palavra_surebet = (
            "surebet"
            if quantidade == 1
            else "surebets"
        )

        insights.append(
            f"A casa {lider['casa']} "
            f"aparece em {quantidade} "
            f"{palavra_surebet}."
        )

    return insights