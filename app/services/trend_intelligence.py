from typing import Any


def analisar_trend(
    trend: dict[str, Any],
) -> dict[str, Any]:
    """
    Converte o resultado do Trend Engine em
    um indicador de inteligência.
    """

    if trend.get("status") != "OK":
        return {
            "score": 0,
            "prioridade": "SEM_DADOS",
            "descricao": (
                "Ainda não existem dados suficientes "
                "para análise."
            ),
            "alerta": False,
        }

    direcao = trend.get(
        "direcao",
        "ESTAVEL",
    )

    forca = float(
        trend.get(
            "forca",
            0,
        )
    )

    score = forca

    if direcao == "SUBINDO":
        score += 20

    elif direcao == "CAINDO":
        score -= 10

    score = max(
        0,
        min(
            100,
            round(score),
        ),
    )

    if score >= 90:
        prioridade = "MUITO_ALTA"

    elif score >= 75:
        prioridade = "ALTA"

    elif score >= 55:
        prioridade = "MEDIA"

    elif score >= 30:
        prioridade = "BAIXA"

    else:
        prioridade = "MUITO_BAIXA"

    return {
        "score": score,
        "prioridade": prioridade,
        "descricao": (
            f"Tendência {direcao.lower()} "
            f"com intensidade {forca:.1f}."
        ),
        "alerta": score >= 75,
    }