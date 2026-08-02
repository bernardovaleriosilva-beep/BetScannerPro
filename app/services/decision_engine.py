from typing import Any


def decidir_surebet(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Motor responsável por decidir
    a melhor ação para uma surebet.
    """

    opportunity = float(
        surebet.get(
            "opportunity_score",
            0,
        )
    )

    intelligence = float(
        surebet.get(
            "opportunity_intelligence_score",
            0,
        )
    )

    trend = float(
        surebet.get(
            "surebet_intelligence_score",
            0,
        )
    )

    lucro = float(
        surebet.get(
            "lucro_percentual",
            0,
        )
    )

    score = (
        opportunity * 0.40
        + intelligence * 0.30
        + trend * 0.20
        + min(lucro * 2, 10)
    )

    score = round(
        min(score, 100),
        1,
    )

    if score >= 90:
        return {
            "acao": "EXECUTAR",
            "confianca": score,
            "prioridade": "CRITICA",
            "motivo": (
                "Excelente oportunidade."
            ),
        }

    if score >= 75:
        return {
            "acao": "EXECUTAR",
            "confianca": score,
            "prioridade": "ALTA",
            "motivo": (
                "Alta confiança para execução."
            ),
        }

    if score >= 55:
        return {
            "acao": "AGUARDAR",
            "confianca": score,
            "prioridade": "MEDIA",
            "motivo": (
                "Vale acompanhar antes de entrar."
            ),
        }

    return {
        "acao": "DESCARTAR",
        "confianca": score,
        "prioridade": "BAIXA",
        "motivo": (
            "Risco elevado."
        ),
    }