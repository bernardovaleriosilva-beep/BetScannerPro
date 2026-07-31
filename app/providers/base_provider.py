from abc import ABC, abstractmethod
from typing import Any


class BaseProvider(ABC):
    """
    Interface base para provedores de odds.

    Todo provider deve implementar a busca de jogos
    no formato esperado pelo scanner.
    """

    @abstractmethod
    def buscar_jogos(self) -> list[dict[str, Any]]:
        """
        Retorna uma lista de jogos no formato padrão
        utilizado pelo scanner.
        """
        raise NotImplementedError