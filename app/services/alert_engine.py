from typing import Any


def avaliar_alertas(
    surebet: dict[str, Any],
) -> list[str]:
    alertas: list[str] = []

    lucro = float(
        surebet.get("lucro_percentual", 0),
    )

    score = int(
        surebet.get("opportunity_score", 0),
    )

    mercado = (
        surebet.get("mercado") or ""
    ).lower()

    if lucro >= 5:
        alertas.append(
            "Lucro superior a 5%"
        )

    if lucro >= 10:
        alertas.append(
            "Lucro excepcional"
        )

    if score >= 90:
        alertas.append(
            "Opportunity Score acima de 90"
        )

    if mercado == "h2h":
        alertas.append(
            "Mercado H2H"
        )

    return alertas