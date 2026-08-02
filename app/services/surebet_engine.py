from typing import Any


def analisar_surebet(
    odds: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Analisa uma surebet utilizando os indicadores
    individuais das odds.
    """

    if not odds:
        return {
            "score": 0,
            "prioridade": "SEM_DADOS",
            "descricao": (
                "Nenhuma odd encontrada."
            ),
        }

    soma = 0.0

    tendencias_subindo = 0

    alertas = 0

    for odd in odds:
        intelligence = odd.get(
            "trend_intelligence",
            {},
        )

        soma += float(
            intelligence.get(
                "score",
                0,
            )
        )

        if (
            odd.get("trend", {})
            .get("direcao")
            == "SUBINDO"
        ):
            tendencias_subindo += 1

        if intelligence.get(
            "alerta",
            False,
        ):
            alertas += 1

    score = soma / len(odds)

    if tendencias_subindo == len(odds):
        score += 10

    if alertas == len(odds):
        score += 10

    score = min(
        100,
        round(score, 1),
    )

    if score >= 90:
        prioridade = "CRITICA"

    elif score >= 75:
        prioridade = "ALTA"

    elif score >= 55:
        prioridade = "MEDIA"

    else:
        prioridade = "BAIXA"

    return {
        "score": score,
        "prioridade": prioridade,
        "tendencias_subindo": (
            tendencias_subindo
        ),
        "odds_em_alerta": alertas,
        "descricao": (
            "Análise consolidada da surebet."
        ),
    }