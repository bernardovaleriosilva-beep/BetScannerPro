from typing import Any


def _limitar(
    valor: float,
    minimo: float,
    maximo: float,
) -> float:
    return max(
        minimo,
        min(maximo, valor),
    )


def calcular_opportunity_intelligence(
    *,
    lucro_percentual: float,
    opportunity_score: float,
    tendencia: str,
    volatilidade: str,
    quantidade_mudancas: int,
) -> dict[str, Any]:
    """
    Calcula um índice de prioridade para
    uma oportunidade de surebet.

    O objetivo é responder:

    "Esta oportunidade merece atenção agora?"
    """

    score = 0.0

    motivos: list[str] = []

    # -------------------------
    # Lucro
    # -------------------------

    if lucro_percentual >= 8:
        score += 30
        motivos.append(
            "Lucro elevado."
        )

    elif lucro_percentual >= 5:
        score += 22
        motivos.append(
            "Lucro acima da média."
        )

    elif lucro_percentual >= 3:
        score += 15

    else:
        score += 8

    # -------------------------
    # Opportunity Score
    # -------------------------

    score += (
        opportunity_score * 0.35
    )

    # -------------------------
    # Tendência
    # -------------------------

    tendencia = (
        tendencia.upper()
        if tendencia
        else "ESTAVEL"
    )

    if tendencia == "ALTA":
        score += 12
        motivos.append(
            "Movimento favorável."
        )

    elif tendencia == "ESTAVEL":
        score += 8

    else:
        score += 3
        motivos.append(
            "Movimento desfavorável."
        )

    # -------------------------
    # Volatilidade
    # -------------------------

    volatilidade = (
        volatilidade.upper()
        if volatilidade
        else "SEM_DADOS"
    )

    if volatilidade == "BAIXA":
        score += 12
        motivos.append(
            "Baixa volatilidade."
        )

    elif volatilidade == "MEDIA":
        score += 7

    elif volatilidade == "ALTA":
        score -= 8
        motivos.append(
            "Alta volatilidade."
        )

    # -------------------------
    # Mudanças
    # -------------------------

    if quantidade_mudancas <= 2:
        score += 8

    elif quantidade_mudancas <= 5:
        score += 4

    else:
        score -= 5
        motivos.append(
            "Muitas alterações recentes."
        )

    score = round(
        _limitar(score, 0, 100),
        2,
    )

    if score >= 90:
        prioridade = "MAXIMA"

    elif score >= 75:
        prioridade = "ALTA"

    elif score >= 55:
        prioridade = "MEDIA"

    else:
        prioridade = "BAIXA"

    return {
        "score": score,
        "prioridade": prioridade,
        "motivos": motivos,
    }