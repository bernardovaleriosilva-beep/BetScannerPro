from typing import Any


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
        surebet["lucro_percentual"],
    )

    estrelas = max(
        1,
        min(5, round(score / 20)),
    )

    return {
        **surebet,
        "opportunity_score": score,
        "estrelas": estrelas,
    }