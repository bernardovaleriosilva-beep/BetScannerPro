from statistics import mean
from typing import Any


def calcular_trend(
    historico: list[float],
) -> dict[str, Any]:
    """
    Analisa a evolução cronológica de uma odd.
    """

    if len(historico) < 3:
        return {
            "status": "SEM_DADOS",
            "direcao": "INDEFINIDA",
            "forca": 0,
            "variacao_media": 0,
            "descricao": (
                "Histórico insuficiente."
            ),
        }

    variacoes = []

    for anterior, atual in zip(
        historico,
        historico[1:],
    ):
        if anterior == 0:
            continue

        variacao = (
            (atual - anterior)
            / anterior
        ) * 100

        variacoes.append(
            variacao,
        )

    if not variacoes:
        return {
            "status": "SEM_DADOS",
            "direcao": "INDEFINIDA",
            "forca": 0,
            "variacao_media": 0,
            "descricao": (
                "Sem variações válidas."
            ),
        }

    media = mean(
        variacoes,
    )

    if media > 0.25:
        direcao = "SUBINDO"

    elif media < -0.25:
        direcao = "CAINDO"

    else:
        direcao = "ESTAVEL"

    forca = min(
        100,
        abs(media) * 25,
    )

    return {
        "status": "OK",
        "direcao": direcao,
        "forca": round(
            forca,
            1,
        ),
        "variacao_media": round(
            media,
            3,
        ),
        "descricao": (
            f"Tendência {direcao.lower()}."
        ),
    }