from datetime import UTC, datetime
from statistics import pstdev
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.historico_odd import HistoricoOdd
from app.models.odd import Odd


def obter_maior_odd(
    banco: Session,
    odd_id: int,
) -> float | None:
    valor = (
        banco.query(
            func.max(HistoricoOdd.valor),
        )
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .scalar()
    )

    return (
        float(valor)
        if valor is not None
        else None
    )


def obter_menor_odd(
    banco: Session,
    odd_id: int,
) -> float | None:
    valor = (
        banco.query(
            func.min(HistoricoOdd.valor),
        )
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .scalar()
    )

    return (
        float(valor)
        if valor is not None
        else None
    )


def obter_quantidade_mudancas(
    banco: Session,
    odd_id: int,
) -> int:
    quantidade_registros = (
        banco.query(
            func.count(HistoricoOdd.id),
        )
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .scalar()
        or 0
    )

    return max(
        int(quantidade_registros) - 1,
        0,
    )


def obter_variacao_percentual(
    banco: Session,
    odd_id: int,
) -> float | None:
    primeiro_historico = (
        banco.query(HistoricoOdd)
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .order_by(
            HistoricoOdd.data_hora.asc(),
            HistoricoOdd.id.asc(),
        )
        .first()
    )

    odd_atual = (
        banco.query(Odd)
        .filter(
            Odd.id == odd_id,
        )
        .first()
    )

    if (
        primeiro_historico is None
        or odd_atual is None
    ):
        return None

    valor_inicial = float(
        primeiro_historico.valor,
    )

    valor_atual = float(
        odd_atual.odd,
    )

    if valor_inicial == 0:
        return None

    variacao = (
        (valor_atual - valor_inicial)
        / valor_inicial
    ) * 100

    return round(
        variacao,
        2,
    )


def obter_tempo_desde_ultima_atualizacao(
    banco: Session,
    odd_id: int,
) -> float | None:
    odd = (
        banco.query(Odd)
        .filter(
            Odd.id == odd_id,
        )
        .first()
    )

    if (
        odd is None
        or odd.ultima_atualizacao is None
    ):
        return None

    agora = datetime.now(
        UTC,
    ).replace(
        tzinfo=None,
    )

    diferenca = (
        agora - odd.ultima_atualizacao
    )

    return max(
        diferenca.total_seconds(),
        0.0,
    )


def obter_ultima_atualizacao(
    banco: Session,
    odd_id: int,
) -> datetime | None:
    return (
        banco.query(
            func.max(
                HistoricoOdd.data_hora,
            ),
        )
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .scalar()
    )


def obter_tendencia(
    banco: Session,
    odd_id: int,
) -> str:
    historico = (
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

    if len(historico) < 2:
        return "ESTAVEL"

    primeiro_valor = float(
        historico[0].valor,
    )

    ultimo_valor = float(
        historico[-1].valor,
    )

    diferenca = (
        ultimo_valor - primeiro_valor
    )

    tolerancia = 0.001

    if diferenca > tolerancia:
        return "ALTA"

    if diferenca < -tolerancia:
        return "BAIXA"

    return "ESTAVEL"


def obter_volatilidade(
    banco: Session,
    odd_id: int,
) -> dict[str, Any]:
    valores = [
        float(valor)
        for (valor,) in (
            banco.query(
                HistoricoOdd.valor,
            )
            .filter(
                HistoricoOdd.odd_id
                == odd_id,
            )
            .order_by(
                HistoricoOdd.data_hora.asc(),
                HistoricoOdd.id.asc(),
            )
            .all()
        )
    ]

    if len(valores) < 2:
        return {
            "nivel": "SEM_DADOS",
            "desvio_padrao": 0.0,
            "variacao_relativa": 0.0,
        }

    media = sum(valores) / len(valores)

    desvio_padrao = float(
        pstdev(valores),
    )

    variacao_relativa = (
        desvio_padrao / media * 100
        if media != 0
        else 0.0
    )

    if variacao_relativa < 1:
        nivel = "BAIXA"
    elif variacao_relativa < 3:
        nivel = "MEDIA"
    else:
        nivel = "ALTA"

    return {
        "nivel": nivel,
        "desvio_padrao": round(
            desvio_padrao,
            4,
        ),
        "variacao_relativa": round(
            variacao_relativa,
            2,
        ),
    }


def gerar_estatisticas_odd(
    banco: Session,
    odd_id: int,
) -> dict[str, Any]:
    """
    Gera o resumo analítico completo
    do histórico de uma odd.
    """

    maior_odd = obter_maior_odd(
        banco=banco,
        odd_id=odd_id,
    )

    menor_odd = obter_menor_odd(
        banco=banco,
        odd_id=odd_id,
    )

    variacao = obter_variacao_percentual(
        banco=banco,
        odd_id=odd_id,
    )

    quantidade_mudancas = (
        obter_quantidade_mudancas(
            banco=banco,
            odd_id=odd_id,
        )
    )

    tendencia = obter_tendencia(
        banco=banco,
        odd_id=odd_id,
    )

    volatilidade = obter_volatilidade(
        banco=banco,
        odd_id=odd_id,
    )

    ultima_atualizacao = (
        obter_ultima_atualizacao(
            banco=banco,
            odd_id=odd_id,
        )
    )

    segundos_desde_atualizacao = (
        obter_tempo_desde_ultima_atualizacao(
            banco=banco,
            odd_id=odd_id,
        )
    )

    return {
        "maior_odd": maior_odd,
        "menor_odd": menor_odd,
        "variacao_percentual": variacao,
        "quantidade_mudancas": (
            quantidade_mudancas
        ),
        "tendencia": tendencia,
        "volatilidade": volatilidade,
        "ultima_atualizacao": (
            ultima_atualizacao
        ),
        "segundos_desde_atualizacao": (
            round(
                segundos_desde_atualizacao,
                2,
            )
            if segundos_desde_atualizacao
            is not None
            else None
        ),
    }