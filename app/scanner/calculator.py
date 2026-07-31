from typing import Any


def obter_melhores_odds(
    jogo: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    melhores_odds: dict[str, dict[str, Any]] = {}

    for casa in jogo.get("bookmakers", []):
        nome_casa = casa.get("title", "Casa não informada")

        for mercado in casa.get("markets", []):
            if mercado.get("key") != "h2h":
                continue

            for opcao in mercado.get("outcomes", []):
                resultado = opcao.get("name")
                preco = opcao.get("price")

                if not resultado or preco is None:
                    continue

                try:
                    odd = float(preco)
                except (TypeError, ValueError):
                    continue

                if odd <= 1:
                    continue

                atual = melhores_odds.get(resultado)

                if atual is None or odd > atual["odd"]:
                    melhores_odds[resultado] = {
                        "odd": odd,
                        "casa": nome_casa,
                    }

    return melhores_odds


def calcular_surebet(
    jogo: dict[str, Any],
    banca_total: float,
    lucro_minimo: float = 0.0,
) -> dict[str, Any] | None:
    mandante = jogo.get("home_team")
    visitante = jogo.get("away_team")

    if not mandante or not visitante:
        return None

    melhores_odds = obter_melhores_odds(jogo)
    resultados = [mandante, "Draw", visitante]

    if not all(resultado in melhores_odds for resultado in resultados):
        return None

    soma_probabilidades = sum(
        1 / melhores_odds[resultado]["odd"]
        for resultado in resultados
    )

    if soma_probabilidades >= 1:
        return None

    retorno_estimado = banca_total / soma_probabilidades
    lucro_estimado = retorno_estimado - banca_total
    lucro_percentual = (lucro_estimado / banca_total) * 100

    if lucro_percentual < lucro_minimo:
        return None

    apostas = []

    for resultado in resultados:
        dados = melhores_odds[resultado]

        valor_apostar = (
            banca_total * (1 / dados["odd"]) / soma_probabilidades
        )

        apostas.append(
            {
                "resultado": "Empate" if resultado == "Draw" else resultado,
                "casa": dados["casa"],
                "odd": round(dados["odd"], 2),
                "valor_apostar": round(valor_apostar, 2),
            }
        )

    return {
        "id": jogo.get("id"),
        "jogo": f"{mandante} x {visitante}",
        "inicio": jogo.get("commence_time"),
        "lucro_percentual": round(lucro_percentual, 2),
        "banca_total": round(banca_total, 2),
        "retorno_estimado": round(retorno_estimado, 2),
        "lucro_estimado": round(lucro_estimado, 2),
        "apostas": apostas,
    }