from statistics import mean
from typing import Any

from sqlalchemy.orm import Session

from app.models.historico_odd import HistoricoOdd


def _limitar(
    valor: float,
    minimo: float,
    maximo: float,
) -> float:
    return max(
        minimo,
        min(maximo, valor),
    )


def _obter_valores_recentes(
    banco: Session,
    odd_id: int,
    limite: int = 20,
) -> list[float]:
    registros = (
        banco.query(HistoricoOdd)
        .filter(
            HistoricoOdd.odd_id == odd_id,
        )
        .order_by(
            HistoricoOdd.data_hora.desc(),
            HistoricoOdd.id.desc(),
        )
        .limit(limite)
        .all()
    )

    registros.reverse()

    return [
        float(registro.valor)
        for registro in registros
    ]


def _calcular_variacoes(
    valores: list[float],
) -> list[float]:
    variacoes: list[float] = []

    for anterior, atual in zip(
        valores,
        valores[1:],
    ):
        if anterior == 0:
            continue

        variacao = (
            (atual - anterior)
            / anterior
        ) * 100

        variacoes.append(variacao)

    return variacoes


def _classificar_movimento(
    variacao_media: float,
) -> str:
    tolerancia = 0.05

    if variacao_media > tolerancia:
        return "ALTA"

    if variacao_media < -tolerancia:
        return "BAIXA"

    return "ESTAVEL"


def _calcular_consistencia(
    variacoes: list[float],
    movimento: str,
) -> float:
    if not variacoes:
        return 0.0

    if movimento == "ALTA":
        coerentes = sum(
            1
            for variacao in variacoes
            if variacao > 0
        )
    elif movimento == "BAIXA":
        coerentes = sum(
            1
            for variacao in variacoes
            if variacao < 0
        )
    else:
        coerentes = sum(
            1
            for variacao in variacoes
            if abs(variacao) <= 0.05
        )

    return (
        coerentes
        / len(variacoes)
    ) * 100


def gerar_previsao_odd(
    banco: Session,
    odd_id: int,
) -> dict[str, Any]:
    """
    Gera uma estimativa determinística baseada
    exclusivamente no histórico recente da odd.

    Não representa garantia de comportamento futuro.
    """

    valores = _obter_valores_recentes(
        banco=banco,
        odd_id=odd_id,
    )

    if len(valores) < 3:
        return {
            "status": "DADOS_INSUFICIENTES",
            "movimento_estimado": "INDEFINIDO",
            "confianca_percentual": 0.0,
            "valor_estimado": (
                valores[-1]
                if valores
                else None
            ),
            "pontos_analisados": len(valores),
            "explicacao": (
                "São necessários pelo menos três "
                "registros históricos para gerar "
                "uma estimativa."
            ),
            "aviso": (
                "Esta análise não garante o "
                "comportamento futuro da odd."
            ),
        }

    variacoes = _calcular_variacoes(
        valores,
    )

    if not variacoes:
        return {
            "status": "DADOS_INSUFICIENTES",
            "movimento_estimado": "INDEFINIDO",
            "confianca_percentual": 0.0,
            "valor_estimado": valores[-1],
            "pontos_analisados": len(valores),
            "explicacao": (
                "Não foi possível calcular variações "
                "válidas entre os registros."
            ),
            "aviso": (
                "Esta análise não garante o "
                "comportamento futuro da odd."
            ),
        }

    variacao_media = mean(
        variacoes,
    )

    movimento = _classificar_movimento(
        variacao_media,
    )

    consistencia = _calcular_consistencia(
        variacoes,
        movimento,
    )

    intensidade = min(
        abs(variacao_media) * 20,
        20,
    )

    confianca = _limitar(
        35
        + consistencia * 0.45
        + intensidade,
        0,
        95,
    )

    ultimo_valor = valores[-1]

    valor_estimado = max(
        1.0,
        ultimo_valor
        * (
            1
            + variacao_media / 100
        ),
    )

    if movimento == "ALTA":
        explicacao = (
            "O histórico recente apresenta predominância "
            "de movimentos positivos."
        )
    elif movimento == "BAIXA":
        explicacao = (
            "O histórico recente apresenta predominância "
            "de movimentos negativos."
        )
    else:
        explicacao = (
            "As últimas alterações indicam estabilidade "
            "na cotação."
        )

    return {
        "status": "OK",
        "movimento_estimado": movimento,
        "confianca_percentual": round(
            confianca,
            2,
        ),
        "valor_atual": round(
            ultimo_valor,
            4,
        ),
        "valor_estimado": round(
            valor_estimado,
            4,
        ),
        "variacao_media_percentual": round(
            variacao_media,
            4,
        ),
        "consistencia_percentual": round(
            consistencia,
            2,
        ),
        "pontos_analisados": len(valores),
        "explicacao": explicacao,
        "aviso": (
            "Estimativa baseada apenas no histórico "
            "recente; não é garantia de resultado."
        ),
    }