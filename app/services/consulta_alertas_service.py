from app.models.alerta import Alerta


def listar_alertas_recentes(
    banco,
    limite: int = 20,
):
    if limite <= 0:
        limite = 20

    alertas = (
        banco.query(Alerta)
        .order_by(Alerta.criado_em.desc())
        .limit(limite)
        .all()
    )

    return alertas