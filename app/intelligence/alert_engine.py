from __future__ import annotations

import logging
import math
from datetime import datetime, timezone
from typing import Any


LOGGER = logging.getLogger(__name__)

ALERT_ENGINE_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_SEM_ALERTA = "SEM_ALERTA"
STATUS_ERRO = "ERRO"

ALERT_LEVEL_ORDER: dict[str, int] = {
    "CRITICO": 5,
    "ALTO": 4,
    "MODERADO": 3,
    "BAIXO": 2,
    "INFORMATIVO": 1,
    "SEM_ALERTA": 0,
}


def _agora_iso() -> str:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float finito.
    """

    try:
        numero = float(valor)

        if not math.isfinite(numero):
            return padrao

        return numero

    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    """
    Normaliza um valor textual.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna apenas dicionários válidos.
    """

    if isinstance(
        valor,
        dict,
    ):
        return valor

    return {}


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    """
    Retorna apenas listas válidas.
    """

    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Limita um valor ao intervalo informado.
    """

    numero = _normalizar_numero(
        valor,
    )

    return max(
        minimo,
        min(
            maximo,
            numero,
        ),
    )


def _arredondar(
    valor: Any,
    casas: int = 2,
) -> float:
    """
    Normaliza e arredonda um valor numérico.
    """

    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _obter_summary(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resumo executivo do Orchestrator.
    """

    return _normalizar_objeto(
        resultado.get(
            "executive_summary",
        )
    )


def _obter_prediction(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resultado do Prediction Engine.
    """

    return _normalizar_objeto(
        resultado.get(
            "prediction",
        )
    )


def _obter_decision(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resultado do Decision Engine.
    """

    return _normalizar_objeto(
        resultado.get(
            "decision_analysis",
        )
    )


def _obter_recommendation(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resultado do Recommendation Engine.
    """

    return _normalizar_objeto(
        resultado.get(
            "recommendation",
        )
    )


def _obter_ml_prediction(
    prediction: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resultado de Machine Learning anexado
    ao Prediction Engine.
    """

    return _normalizar_objeto(
        prediction.get(
            "machine_learning_prediction",
        )
    )


def _obter_metrics(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o bloco metrics.
    """

    return _normalizar_objeto(
        resultado.get(
            "metrics",
        )
    )


def _avaliar_regras(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Avalia as regras e calcula os pontos de alerta.
    """

    summary = _obter_summary(
        resultado,
    )

    prediction = _obter_prediction(
        resultado,
    )

    decision = _obter_decision(
        resultado,
    )

    recommendation = _obter_recommendation(
        resultado,
    )

    prediction_metrics = _obter_metrics(
        prediction,
    )

    decision_metrics = _obter_metrics(
        decision,
    )

    ml_prediction = _obter_ml_prediction(
        prediction,
    )

    acao = _normalizar_texto(
        resultado.get(
            "decision",
            summary.get(
                "decision",
                decision.get(
                    "decision",
                ),
            ),
        ),
        "SEM_DADOS",
    ).upper()

    prioridade = _normalizar_texto(
        resultado.get(
            "priority",
            summary.get(
                "priority",
                decision.get(
                    "priority",
                ),
            ),
        ),
        "SEM_DADOS",
    ).upper()

    confianca = _normalizar_texto(
        resultado.get(
            "confidence",
            summary.get(
                "confidence",
                decision.get(
                    "confidence",
                ),
            ),
        ),
        "SEM_DADOS",
    ).upper()

    overall_score = _limitar(
        resultado.get(
            "overall_score",
            summary.get(
                "overall_score",
                decision.get(
                    "score",
                    0.0,
                ),
            ),
        )
    )

    prediction_score = _limitar(
        prediction.get(
            "score",
            summary.get(
                "prediction_score",
                0.0,
            ),
        )
    )

    survival_probability = _limitar(
        summary.get(
            "survival_probability",
            prediction_metrics.get(
                "survival_probability",
                0.0,
            ),
        )
    )

    expected_profit = _normalizar_numero(
        summary.get(
            "expected_profit_percent",
            prediction_metrics.get(
                "expected_profit_percent",
                0.0,
            ),
        )
    )

    estimated_lifetime = max(
        0.0,
        _normalizar_numero(
            summary.get(
                "estimated_lifetime_minutes",
                prediction_metrics.get(
                    "estimated_lifetime_minutes",
                    0.0,
                ),
            )
        ),
    )

    risk_score = _limitar(
        prediction_metrics.get(
            "risk_score",
            decision_metrics.get(
                "risk_score",
                0.0,
            ),
        )
    )

    volatility_score = _limitar(
        prediction_metrics.get(
            "volatility_score",
            decision_metrics.get(
                "volatility_score",
                0.0,
            ),
        )
    )

    similarity_score = _limitar(
        prediction_metrics.get(
            "similarity_score",
            decision_metrics.get(
                "similarity_score",
                0.0,
            ),
        )
    )

    ml_available = bool(
        ml_prediction.get(
            "model_available",
            False,
        )
    )

    ml_probability = _limitar(
        ml_prediction.get(
            "probabilidade_sobrevivencia",
            ml_prediction.get(
                "survival_probability",
                0.0,
            ),
        )
    )

    ml_action = _normalizar_texto(
        ml_prediction.get(
            "acao_recomendada",
        ),
        "SEM_DADOS",
    ).upper()

    pontos = 0.0
    reasons: list[str] = []
    critical_reasons: list[str] = []

    if acao == "ENTRAR_AGORA":
        pontos += 30.0
        reasons.append(
            "O Decision Engine recomendou ENTRAR_AGORA."
        )

    elif acao == "OBSERVAR":
        pontos += 12.0
        reasons.append(
            "A oportunidade foi classificada para observação."
        )

    if prioridade == "CRITICA":
        pontos += 24.0
        reasons.append(
            "A prioridade operacional é CRITICA."
        )
        critical_reasons.append(
            "Prioridade crítica."
        )

    elif prioridade == "URGENTE":
        pontos += 18.0
        reasons.append(
            "A prioridade operacional é URGENTE."
        )

    elif prioridade == "ALTA":
        pontos += 8.0

    if overall_score >= 90:
        pontos += 18.0
        reasons.append(
            "O AI Score geral está acima de 90."
        )

    elif overall_score >= 80:
        pontos += 10.0
        reasons.append(
            "O AI Score geral está acima de 80."
        )

    if prediction_score >= 90:
        pontos += 14.0
        reasons.append(
            "O Prediction Score está acima de 90."
        )

    elif prediction_score >= 80:
        pontos += 7.0

    if survival_probability >= 90:
        pontos += 12.0
        reasons.append(
            "A probabilidade estimada de sobrevivência está acima de 90%."
        )

    elif survival_probability >= 80:
        pontos += 6.0

    if expected_profit >= 8:
        pontos += 15.0
        reasons.append(
            "O lucro esperado está acima de 8%."
        )

    elif expected_profit >= 6:
        pontos += 10.0
        reasons.append(
            "O lucro esperado está acima de 6%."
        )

    elif expected_profit >= 4:
        pontos += 5.0

    if risk_score <= 8:
        pontos += 12.0
        reasons.append(
            "O Risk Score está em nível muito baixo."
        )

    elif risk_score <= 15:
        pontos += 7.0

    if volatility_score <= 10:
        pontos += 8.0
        reasons.append(
            "A volatilidade está em nível muito baixo."
        )

    elif volatility_score <= 20:
        pontos += 4.0

    if similarity_score >= 95:
        pontos += 10.0
        reasons.append(
            "A Similarity Engine encontrou caso quase idêntico."
        )

    elif similarity_score >= 85:
        pontos += 5.0

    if ml_available:
        if ml_probability >= 90:
            pontos += 15.0
            reasons.append(
                "O modelo de Machine Learning confirmou sobrevivência acima de 90%."
            )

        elif ml_probability >= 75:
            pontos += 8.0
            reasons.append(
                "O modelo de Machine Learning confirmou cenário favorável."
            )

        if ml_action == "EXECUTAR":
            pontos += 10.0
            reasons.append(
                "O modelo de Machine Learning recomendou EXECUTAR."
            )

    if (
        estimated_lifetime > 0
        and estimated_lifetime <= 5
    ):
        pontos += 10.0
        reasons.append(
            "A janela estimada de execução é curta."
        )

    if confianca in {
        "MUITO_BAIXA",
        "BAIXA",
    }:
        pontos -= 12.0
        reasons.append(
            "A confiança geral está baixa."
        )

    if acao == "DESCARTAR":
        pontos = min(
            pontos,
            20.0,
        )
        reasons.append(
            "A oportunidade foi marcada para descarte."
        )

    return {
        "score": _limitar(
            pontos,
        ),
        "decision": acao,
        "priority": prioridade,
        "confidence": confianca,
        "reasons": reasons,
        "critical_reasons": critical_reasons,
        "metrics": {
            "overall_score": _arredondar(
                overall_score,
            ),
            "prediction_score": _arredondar(
                prediction_score,
            ),
            "survival_probability": _arredondar(
                survival_probability,
            ),
            "expected_profit_percent": _arredondar(
                expected_profit,
                4,
            ),
            "estimated_lifetime_minutes": _arredondar(
                estimated_lifetime,
                4,
            ),
            "risk_score": _arredondar(
                risk_score,
            ),
            "volatility_score": _arredondar(
                volatility_score,
            ),
            "similarity_score": _arredondar(
                similarity_score,
            ),
            "machine_learning_available": (
                ml_available
            ),
            "machine_learning_probability": (
                _arredondar(
                    ml_probability,
                )
                if ml_available
                else None
            ),
            "machine_learning_action": (
                ml_action
                if ml_available
                else None
            ),
        },
    }


def _classificar_nivel_alerta(
    score: float,
    *,
    critical_reasons: list[str],
) -> str:
    """
    Classifica o nível do alerta.
    """

    valor = _limitar(
        score,
    )

    if critical_reasons or valor >= 90:
        return "CRITICO"

    if valor >= 70:
        return "ALTO"

    if valor >= 50:
        return "MODERADO"

    if valor >= 30:
        return "BAIXO"

    if valor > 0:
        return "INFORMATIVO"

    return "SEM_ALERTA"


def _deve_emitir_alerta(
    *,
    score: float,
    decision: str,
    priority: str,
    minimum_score: float,
) -> bool:
    """
    Decide se o alerta deve ser emitido.
    """

    if decision == "ENTRAR_AGORA":
        return True

    if priority in {
        "CRITICA",
        "URGENTE",
    }:
        return True

    return score >= minimum_score


def _selecionar_canais(
    *,
    alert_level: str,
    requested_channels: list[str] | None,
) -> list[str]:
    """
    Seleciona os canais recomendados.
    """

    if requested_channels:
        canais = [
            _normalizar_texto(
                canal,
                "",
            ).lower()
            for canal in requested_channels
        ]

        return [
            canal
            for canal in canais
            if canal
        ]

    if alert_level == "CRITICO":
        return [
            "dashboard",
            "websocket",
            "telegram",
        ]

    if alert_level == "ALTO":
        return [
            "dashboard",
            "websocket",
        ]

    if alert_level == "MODERADO":
        return [
            "dashboard",
        ]

    if alert_level in {
        "BAIXO",
        "INFORMATIVO",
    }:
        return [
            "dashboard",
        ]

    return []


def analisar_alerta(
    orchestrator_result: dict[str, Any],
    *,
    minimum_score: float = 50.0,
    channels: list[str] | None = None,
) -> dict[str, Any]:
    """
    Analisa um resultado do AI Orchestrator e decide
    se um alerta deve ser emitido.
    """

    if not isinstance(
        orchestrator_result,
        dict,
    ):
        raise TypeError(
            "orchestrator_result deve ser um dicionário."
        )

    avaliacao = _avaliar_regras(
        orchestrator_result,
    )

    alert_score = _limitar(
        avaliacao[
            "score"
        ]
    )

    alert_level = _classificar_nivel_alerta(
        alert_score,
        critical_reasons=avaliacao[
            "critical_reasons"
        ],
    )

    alert = _deve_emitir_alerta(
        score=alert_score,
        decision=avaliacao[
            "decision"
        ],
        priority=avaliacao[
            "priority"
        ],
        minimum_score=_limitar(
            minimum_score,
        ),
    )

    if not alert:
        alert_level = "SEM_ALERTA"

    summary = _obter_summary(
        orchestrator_result,
    )

    metadata = _normalizar_objeto(
        orchestrator_result.get(
            "metadata",
        )
    )

    selected_channels = _selecionar_canais(
        alert_level=alert_level,
        requested_channels=channels,
    ) if alert else []

    status = (
        STATUS_OK
        if alert
        else STATUS_SEM_ALERTA
    )

    return {
        "engine": "ALERT_ENGINE",
        "engine_version": (
            ALERT_ENGINE_VERSION
        ),
        "status": status,
        "generated_at": _agora_iso(),
        "alert": alert,
        "alert_level": alert_level,
        "alert_score": _arredondar(
            alert_score,
        ),
        "decision": avaliacao[
            "decision"
        ],
        "priority": avaliacao[
            "priority"
        ],
        "confidence": avaliacao[
            "confidence"
        ],
        "title": (
            summary.get(
                "title",
                "Alerta BetScanner Pro",
            )
        ),
        "message": (
            summary.get(
                "recommended_action",
                summary.get(
                    "explanation",
                    "Nova análise disponível.",
                ),
            )
        ),
        "channels": selected_channels,
        "reasons": avaliacao[
            "reasons"
        ],
        "critical_reasons": avaliacao[
            "critical_reasons"
        ],
        "metrics": avaliacao[
            "metrics"
        ],
        "metadata": {
            "surebet_id": metadata.get(
                "surebet_id",
            ),
            "jogo_id": metadata.get(
                "jogo_id",
            ),
            "mercado": metadata.get(
                "mercado",
            ),
            "esporte": metadata.get(
                "esporte",
            ),
            "campeonato": metadata.get(
                "campeonato",
            ),
            "minimum_score": _arredondar(
                minimum_score,
            ),
        },
        "disclaimer": (
            "O Alert Engine apenas sinaliza oportunidades "
            "com base nas análises disponíveis. O alerta "
            "não garante lucro, aceitação das apostas ou "
            "permanência das odds."
        ),
    }


def analisar_alerta_seguro(
    orchestrator_result: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o Alert Engine sem propagar falhas.
    """

    try:
        return analisar_alerta(
            orchestrator_result,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do Alert Engine."
        )

        return {
            "engine": "ALERT_ENGINE",
            "engine_version": (
                ALERT_ENGINE_VERSION
            ),
            "status": STATUS_ERRO,
            "generated_at": _agora_iso(),
            "alert": False,
            "alert_level": "SEM_ALERTA",
            "alert_score": 0.0,
            "decision": "SEM_DADOS",
            "priority": "SEM_DADOS",
            "confidence": "SEM_DADOS",
            "title": "Alerta indisponível",
            "message": (
                "Não foi possível analisar o alerta."
            ),
            "channels": [],
            "reasons": [],
            "critical_reasons": [],
            "metrics": {},
            "metadata": {
                "erro": str(
                    erro,
                ),
            },
        }


def analisar_alertas_lote(
    batch_result: dict[str, Any],
    *,
    minimum_score: float = 50.0,
    channels: list[str] | None = None,
    only_alerts: bool = True,
) -> dict[str, Any]:
    """
    Analisa todos os resultados completos de um lote.
    """

    if not isinstance(
        batch_result,
        dict,
    ):
        raise TypeError(
            "batch_result deve ser um dicionário."
        )

    itens = _normalizar_lista(
        batch_result.get(
            "items",
        )
    )

    alertas: list[dict[str, Any]] = []
    sem_resultado_completo = 0

    for item in itens:
        item_obj = _normalizar_objeto(
            item,
        )

        resultado_completo = _normalizar_objeto(
            item_obj.get(
                "result",
            )
        )

        if not resultado_completo:
            sem_resultado_completo += 1
            continue

        alerta = analisar_alerta_seguro(
            resultado_completo,
            minimum_score=minimum_score,
            channels=channels,
        )

        alerta[
            "batch_index"
        ] = item_obj.get(
            "batch_index",
        )

        if (
            not only_alerts
            or alerta.get(
                "alert",
                False,
            )
        ):
            alertas.append(
                alerta,
            )

    alertas.sort(
        key=lambda item: (
            ALERT_LEVEL_ORDER.get(
                _normalizar_texto(
                    item.get(
                        "alert_level",
                    ),
                    "SEM_ALERTA",
                ).upper(),
                0,
            ),
            _normalizar_numero(
                item.get(
                    "alert_score",
                )
            ),
        ),
        reverse=True,
    )

    total_alertas = sum(
        1
        for item in alertas
        if item.get(
            "alert",
            False,
        )
    )

    return {
        "engine": "ALERT_ENGINE_BATCH",
        "engine_version": (
            ALERT_ENGINE_VERSION
        ),
        "status": STATUS_OK,
        "generated_at": _agora_iso(),
        "total_items": len(
            itens,
        ),
        "total_evaluated": (
            len(
                itens,
            )
            - sem_resultado_completo
        ),
        "total_without_full_result": (
            sem_resultado_completo
        ),
        "total_alerts": total_alertas,
        "minimum_score": _arredondar(
            minimum_score,
        ),
        "only_alerts": bool(
            only_alerts
        ),
        "alerts": alertas,
    }