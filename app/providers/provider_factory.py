from app.providers.base_provider import BaseProvider
from app.providers.mock_provider import MockProvider


def obter_provider() -> BaseProvider:
    """
    Retorna temporariamente o provider simulado
    para testes locais do motor de surebets.
    """

    return MockProvider()