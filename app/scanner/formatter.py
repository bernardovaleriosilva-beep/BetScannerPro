from typing import Any


def formatar_jogo(jogo: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": jogo.get("id"),
        "mandante": jogo.get("home_team"),
        "visitante": jogo.get("away_team"),
        "inicio": jogo.get("commence_time"),
        "quantidade_casas": len(jogo.get("bookmakers", [])),
    }