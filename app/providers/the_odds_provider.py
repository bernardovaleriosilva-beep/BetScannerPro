from typing import Any

from app.providers.base_provider import BaseProvider
from app.providers.the_odds_api import obter_dados_api


class TheOddsProvider(BaseProvider):
    """
    Provider baseado na The Odds API.
    """

    def buscar_jogos(self) -> list[dict[str, Any]]:
        return obter_dados_api()