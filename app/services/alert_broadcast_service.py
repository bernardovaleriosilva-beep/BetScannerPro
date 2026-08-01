from app.websocket.manager import manager


async def enviar_alerta(alerta: dict) -> None:
    """
    Envia um alerta para todos os clientes conectados.
    """

    await manager.broadcast(
        {
            "tipo": "alerta",
            "dados": alerta,
        }
    )