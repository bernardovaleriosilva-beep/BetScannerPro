from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.historico_odd import HistoricoOdd
from app.models.odd import Odd


def obter_maior_odd(
    banco: Session,
    odd_id: int,
):
    return (
        banco.query(func.max(HistoricoOdd.valor))
        .filter(HistoricoOdd.odd_id == odd_id)
        .scalar()
    )


def obter_menor_odd(
    banco: Session,
    odd_id: int,
):
    return (
        banco.query(func.min(HistoricoOdd.valor))
        .filter(HistoricoOdd.odd_id == odd_id)
        .scalar()
    )


def obter_quantidade_mudancas(
    banco: Session,
    odd_id: int,
):
    quantidade_registros = (
        banco.query(func.count(HistoricoOdd.id))
        .filter(HistoricoOdd.odd_id == odd_id)
        .scalar()
    )

    return max(quantidade_registros - 1, 0)


def obter_variacao_percentual(
    banco: Session,
    odd_id: int,
):
    primeiro_historico = (
        banco.query(HistoricoOdd)
        .filter(HistoricoOdd.odd_id == odd_id)
        .order_by(HistoricoOdd.data_hora.asc())
        .first()
    )

    odd_atual = (
        banco.query(Odd)
        .filter(Odd.id == odd_id)
        .first()
    )

    if primeiro_historico is None or odd_atual is None:
        return None

    if primeiro_historico.valor == 0:
        return None

    variacao = (
        (odd_atual.odd - primeiro_historico.valor)
        / primeiro_historico.valor
    ) * 100

    return round(variacao, 2)


def obter_tempo_desde_ultima_atualizacao(
    banco: Session,
    odd_id: int,
):
    odd = (
        banco.query(Odd)
        .filter(Odd.id == odd_id)
        .first()
    )

    if odd is None:
        return None

    if odd.ultima_atualizacao is None:
        return None

    agora = datetime.utcnow()
    diferenca = agora - odd.ultima_atualizacao

    return diferenca.total_seconds()