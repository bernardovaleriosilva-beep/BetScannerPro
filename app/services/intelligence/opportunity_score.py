from typing import Any

from .classifier import classificar_score


def calcular_opportunity_score(
    lucro_percentual: float,
) -> int:
    if lucro_percentual < 1:
        return 20

    if lucro_percentual < 2:
        return 40

    if lucro_percentual < 4:
        return 60

    if lucro_percentual < 6:
        return 80

    return 100


def enriquecer_surebet(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    score = calcular_opportunity_score(
        float(surebet.get("lucro_percentual", 0)),
    )

    estrelas = max(
        1,
        min(5, round(score / 20)),
    )

    return {
        **surebet,
        "opportunity_score": score,
        "estrelas": estrelas,
        "classificacao": classificar_score(score),
    }