from collections import Counter
from typing import Any


def ranking_casas(
    surebets: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    contador = Counter()

    for surebet in surebets:
        for aposta in surebet.get("apostas", []):
            contador[aposta["casa"]] += 1

    return [
        {
            "casa": casa,
            "quantidade": quantidade,
        }
        for casa, quantidade in contador.most_common()
    ]


def ranking_mercados(
    surebets: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    contador = Counter()

    for surebet in surebets:
        mercado = surebet.get("mercado")

        if mercado:
            contador[mercado] += 1

    return [
        {
            "mercado": mercado,
            "quantidade": quantidade,
        }
        for mercado, quantidade in contador.most_common()
    ]