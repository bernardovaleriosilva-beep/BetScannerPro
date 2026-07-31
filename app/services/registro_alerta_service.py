from app.models.alerta import Alerta


def registrar_alerta(
    banco,
    odd,
    variacao: float,
    mensagem: str,
):
    alerta = Alerta(
        odd_id=odd.id,
        variacao=variacao,
        mensagem=mensagem,
    )

    banco.add(alerta)
    banco.commit()
    banco.refresh(alerta)

    return alerta