from sqlalchemy.orm import Session

from app.models.historico_odd import HistoricoOdd


def registrar_historico(
    banco: Session,
    odd_id: int,
    valor: float,
) -> HistoricoOdd:
    """
    Registra um novo valor no histórico da odd.

    O commit deve ser controlado pelo serviço chamador,
    para manter histórico e odd na mesma transação.
    """

    valor_normalizado = float(valor)

    ultimo_historico = (
        banco.query(HistoricoOdd)
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .order_by(
            HistoricoOdd.data_hora.desc(),
            HistoricoOdd.id.desc(),
        )
        .first()
    )

    if (
        ultimo_historico is not None
        and float(ultimo_historico.valor)
        == valor_normalizado
    ):
        return ultimo_historico

    historico = HistoricoOdd(
        odd_id=odd_id,
        valor=valor_normalizado,
    )

    banco.add(historico)
    banco.flush()

    return historico


def listar_historico(
    banco: Session,
    odd_id: int,
) -> list[HistoricoOdd]:
    """
    Lista o histórico completo da odd em ordem cronológica.
    """

    return (
        banco.query(HistoricoOdd)
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .order_by(
            HistoricoOdd.data_hora.asc(),
            HistoricoOdd.id.asc(),
        )
        .all()
    )