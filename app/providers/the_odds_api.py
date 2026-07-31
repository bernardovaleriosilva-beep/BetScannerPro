import os
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ODDS_API_KEY")
SPORT = os.getenv("ODDS_SPORT", "soccer_brazil_campeonato")
REGIONS = os.getenv("ODDS_REGIONS", "eu,uk")
MARKETS = os.getenv("ODDS_MARKETS", "h2h")
ODDS_FORMAT = "decimal"

API_BASE_URL = "https://api.the-odds-api.com/v4"
def obter_dados_api() -> list[dict[str, Any]]:
    if not API_KEY:
        raise RuntimeError(
            "A chave ODDS_API_KEY não foi encontrada. "
            "Confira o arquivo .env na pasta principal."
        )

    url = f"{API_BASE_URL}/sports/{SPORT}/odds"

    params = {
        "apiKey": API_KEY,
        "regions": REGIONS,
        "markets": MARKETS,
        "oddsFormat": ODDS_FORMAT,
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
    except requests.Timeout as erro:
        raise RuntimeError("A consulta à API demorou demais.") from erro
    except requests.HTTPError as erro:
        detalhe = response.text if response is not None else str(erro)
        raise RuntimeError(f"Erro da API de odds: {detalhe}") from erro
    except requests.RequestException as erro:
        raise RuntimeError(f"Falha de conexão com a API: {erro}") from erro

    dados = response.json()

    if not isinstance(dados, list):
        raise RuntimeError("A API retornou um formato inesperado.")

    return dados