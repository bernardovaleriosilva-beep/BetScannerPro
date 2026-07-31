import logging
from typing import Any

from fastapi import WebSocket


logger = logging.getLogger(__name__)


class WebSocketManager:
    """
    Gerencia as conexões WebSocket ativas do BetScanner Pro.
    """

    def __init__(self) -> None:
        self.conexoes_ativas: list[WebSocket] = []

    async def conectar(
        self,
        websocket: WebSocket,
    ) -> None:
        await websocket.accept()

        self.conexoes_ativas.append(websocket)

        logger.info(
            "WebSocket conectado. Total de conexões: %s",
            len(self.conexoes_ativas),
        )

    def desconectar(
        self,
        websocket: WebSocket,
    ) -> None:
        if websocket in self.conexoes_ativas:
            self.conexoes_ativas.remove(websocket)

        logger.info(
            "WebSocket desconectado. Total de conexões: %s",
            len(self.conexoes_ativas),
        )

    async def enviar_para_conexao(
        self,
        websocket: WebSocket,
        dados: dict[str, Any],
    ) -> None:
        await websocket.send_json(dados)

    async def transmitir(
        self,
        dados: dict[str, Any],
    ) -> None:
        """
        Envia uma mensagem para todos os clientes conectados.
        """

        conexoes_desconectadas: list[WebSocket] = []

        for websocket in self.conexoes_ativas:
            try:
                await websocket.send_json(dados)
            except Exception:
                logger.exception(
                    "Erro ao enviar mensagem WebSocket.",
                )

                conexoes_desconectadas.append(websocket)

        for websocket in conexoes_desconectadas:
            self.desconectar(websocket)


websocket_manager = WebSocketManager()