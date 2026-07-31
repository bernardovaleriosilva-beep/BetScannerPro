from sqlalchemy.orm import Session

from app.models.historico_odd import HistoricoOdd


def registrar_historico(
    banco: Session,
    odd_id: int,
    valor: float,
) -> HistoricoOdd:
    historico = HistoricoOdd(
        odd_id=odd_id,
        valor=valor,
    )

    banco.add(historico)

    return historico