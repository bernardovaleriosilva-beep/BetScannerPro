from collections import Counter
from typing import Any


def ranking_casas(
    surebets: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    contador: Counter[str] = Counter()

    for surebet in surebets:
        snapshot = surebet.get("snapshot", [])

        if not isinstance(snapshot, list):
            continue

        casas_da_surebet = {
            item.get("casa")
            for item in snapshot
            if isinstance(item, dict) and item.get("casa")
        }

        for casa in casas_da_surebet:
            contador[casa] += 1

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
    contador: Counter[str] = Counter()

    for surebet in surebets:
        mercado = surebet.get("mercado")

        if mercado:
            contador[str(mercado)] += 1

    return [
        {
            "mercado": mercado,
            "quantidade": quantidade,
        }
        for mercado, quantidade in contador.most_common()
    ]