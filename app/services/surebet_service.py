from dataclasses import dataclass


@dataclass
class ResultadoSurebet:
    existe: bool
    soma_probabilidades: float
    lucro_percentual: float
    retorno_garantido: float
    stakes: list[float]


def calcular_surebet(
    odds: list[float],
    banca_total: float,
) -> ResultadoSurebet:
    """
    Calcula se existe uma surebet e distribui a banca.
    """

    if len(odds) < 2:
        raise ValueError(
            "É necessário informar pelo menos duas odds."
        )

    if any(odd <= 1 for odd in odds):
        raise ValueError(
            "Todas as odds devem ser maiores que 1."
        )

    soma = sum(1 / odd for odd in odds)

    existe = soma < 1

    if not existe:
        return ResultadoSurebet(
            existe=False,
            soma_probabilidades=soma,
            lucro_percentual=0.0,
            retorno_garantido=0.0,
            stakes=[],
        )

    stakes = [
        (banca_total / odd) / soma
        for odd in odds
    ]

    retorno = stakes[0] * odds[0]

    lucro = retorno - banca_total

    lucro_percentual = (
        lucro / banca_total
    ) * 100

    return ResultadoSurebet(
        existe=True,
        soma_probabilidades=soma,
        lucro_percentual=round(
            lucro_percentual,
            2,
        ),
        retorno_garantido=round(
            retorno,
            2,
        ),
        stakes=[
            round(valor, 2)
            for valor in stakes
        ],
    )