import logging
import os
from typing import Any

import requests


logger = logging.getLogger(__name__)

EVENTOS_API_URL = os.getenv(
    "EVENTOS_API_URL",
    "http://127.0.0.1:8000/api/eventos/publicar",
)


def publicar_evento(
    tipo: str,
    dados: dict[str, Any] | None = None,
) -> bool:
    """
    Publica um evento no FastAPI.

    O FastAPI repassa o evento para os clientes WebSocket.
    Uma falha na notificação não interrompe o scanner.
    """

    if not tipo.strip():
        raise ValueError(
            "O tipo do evento não pode ser vazio."
        )

    payload = {
        "tipo": tipo,
        "dados": dados or {},
    }

    try:
        resposta = requests.post(
            EVENTOS_API_URL,
            json=payload,
            timeout=3,
        )

        resposta.raise_for_status()

        logger.info(
            "Evento publicado | Tipo: %s",
            tipo,
        )

        return True

    except requests.RequestException:
        logger.exception(
            "Não foi possível publicar o evento | "
            "Tipo: %s",
            tipo,
        )

        return False