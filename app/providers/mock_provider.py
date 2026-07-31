from typing import Any

from app.providers.base_provider import BaseProvider


class MockProvider(BaseProvider):
    """
    Provider simulado para testes locais.

    Retorna um jogo com duas casas fictícias e odds
    preparadas para formar uma surebet no mercado h2h.
    """

    def buscar_jogos(self) -> list[dict[str, Any]]:
        return [
            {
                "id": "mock-flamengo-palmeiras-001",
                "sport_key": "soccer_brazil_campeonato",
                "sport_title": "Campeonato Brasileiro",
                "commence_time": "2026-08-10T22:00:00Z",
                "home_team": "Flamengo",
                "away_team": "Palmeiras",
                "bookmakers": [
                    {
                        "key": "mock_casa_a",
                        "title": "Casa Mock A",
                        "markets": [
                            {
                                "key": "h2h",
                                "outcomes": [
                                    {
                                        "name": "Flamengo",
                                        "price": 2.55,
                                    },
                                    {
                                        "name": "Draw",
                                        "price": 3.30,
                                    },
                                    {
                                        "name": "Palmeiras",
                                        "price": 2.80,
                                    },
                                ],
                            }
                        ],
                    },
                    {
                        "key": "mock_casa_b",
                        "title": "Casa Mock B",
                        "markets": [
                            {
                                "key": "h2h",
                                "outcomes": [
                                    {
                                        "name": "Flamengo",
                                        "price": 2.20,
                                    },
                                    {
                                        "name": "Draw",
                                        "price": 3.80,
                                    },
                                    {
                                        "name": "Palmeiras",
                                        "price": 3.90,
                                    },
                                ],
                            }
                        ],
                    },
                ],
            }
        ]