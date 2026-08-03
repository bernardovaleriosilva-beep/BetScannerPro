from __future__ import annotations

import logging
from typing import Any

from app.intelligence.engines.decision_models import (
    DecisionComponent,
    DecisionMetrics,
    DecisionResult,
)
from app.intelligence.engines.decision_rules import (
    arredondar,
    calcular_confianca_decisao,
    calcular_decision_score,
    calcular_prioridade,
    calcular_urgencia,
    classificar_decisao,
    decidir_acao,
    gerar_fatores_atencao_decisao,
    gerar_fatores_positivos_decisao,
    gerar_resumo_decisao,
    limitar,
    normalizar_numero,
    obter_status_decisao,
    recomendar_percentual_banca,
)
from app.intelligence.engines.prediction_engine import (
    analisar_previsao,
    analisar_previsao_segura,
)


LOGGER = logging.getLogger(__name__)

DECISION_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"
STATUS_ERRO = "ERRO"


def _normalizar_texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    """
    Normaliza valores textuais.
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


def _normalizar_inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
    """
    Converte um valor em inteiro não negativo.
    """

    try:
        numero = int(
            float(
                valor,
            )
        )

    except (
        TypeError,
        ValueError,
    ):
        return padrao

    return max(
        0,
        numero,
    )


def _obter_metrics(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém as métricas de um resultado.
    """

    return _normalizar_objeto(
        resultado.get(
            "metrics",
        )
    )


def _obter_metadata(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém os metadados de um resultado.
    """

    return _normalizar_objeto(
        resultado.get(
            "metadata",
        )
    )


def _obter_engine_results(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resumo dos engines utilizados pela previsão.
    """

    return _normalizar_objeto(
        resultado.get(
            "engine_results",
        )
    )


def _obter_score_engine(
    engine_results: dict[str, Any],
    nome_engine: str,
) -> float:
    """
    Obtém o score de uma engine do resumo da previsão.
    """

    engine = _normalizar_objeto(
        engine_results.get(
            nome_engine,
        )
    )

    return limitar(
        normalizar_numero(
            engine.get(
                "score",
            )
        )
    )


def _obter_ou_executar_previsao(
    surebet: dict[str, Any],
    *,
    forcar_recalculo: bool,
    prediction_kwargs: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    Reaproveita uma previsão existente ou executa
    o Prediction Engine.
    """

    existente = _normalizar_objeto(
        surebet.get(
            "prediction_engine",
        )
    )

    if (
        existente
        and not forcar_recalculo
    ):
        return existente

    kwargs = prediction_kwargs or {}

    return analisar_previsao(
        surebet,
        **kwargs,
    )


def _extrair_dados_decisao(
    surebet: dict[str, Any],
    prediction: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrai todas as métricas utilizadas pelo
    Decision Engine.
    """

    metrics = _obter_metrics(
        prediction,
    )

    metadata = _obter_metadata(
        prediction,
    )

    engine_results = _obter_engine_results(
        prediction,
    )

    prediction_score = limitar(
        normalizar_numero(
            prediction.get(
                "score",
                surebet.get(
                    "prediction_engine_score",
                    0.0,
                ),
            )
        )
    )

    opportunity_score = limitar(
        normalizar_numero(
            metrics.get(
                "opportunity_score",
                _obter_score_engine(
                    engine_results,
                    "opportunity_engine",
                ),
            )
        )
    )

    risk_score = limitar(
        normalizar_numero(
            metrics.get(
                "risk_score",
                _obter_score_engine(
                    engine_results,
                    "risk_engine",
                ),
            )
        )
    )

    volatility_score = limitar(
        normalizar_numero(
            metrics.get(
                "volatility_score",
                _obter_score_engine(
                    engine_results,
                    "volatility_engine",
                ),
            )
        )
    )

    consensus_score = limitar(
        normalizar_numero(
            metrics.get(
                "consensus_score",
                _obter_score_engine(
                    engine_results,
                    "consensus_engine",
                ),
            )
        )
    )

    trend_score = limitar(
        normalizar_numero(
            metrics.get(
                "trend_score",
                _obter_score_engine(
                    engine_results,
                    "trend_engine",
                ),
            )
        )
    )

    similarity_score = limitar(
        normalizar_numero(
            metrics.get(
                "similarity_score",
                _obter_score_engine(
                    engine_results,
                    "similarity_engine",
                ),
            )
        )
    )

    return {
        "prediction_status": _normalizar_texto(
            prediction.get(
                "status",
            ),
            STATUS_DADOS_INSUFICIENTES,
        ).upper(),
        "prediction_score": prediction_score,
        "prediction_confidence": _normalizar_texto(
            prediction.get(
                "confidence",
            ),
            "MUITO_BAIXA",
        ).upper(),
        "survival_probability": limitar(
            normalizar_numero(
                metrics.get(
                    "survival_probability",
                )
            )
        ),
        "disappearance_probability": limitar(
            normalizar_numero(
                metrics.get(
                    "disappearance_probability",
                )
            )
        ),
        "improvement_probability": limitar(
            normalizar_numero(
                metrics.get(
                    "improvement_probability",
                )
            )
        ),
        "expected_profit_percent": normalizar_numero(
            metrics.get(
                "expected_profit_percent",
            )
        ),
        "estimated_lifetime_minutes": max(
            0.0,
            normalizar_numero(
                metrics.get(
                    "estimated_lifetime_minutes",
                )
            ),
        ),
        "opportunity_score": opportunity_score,
        "risk_score": risk_score,
        "volatility_score": volatility_score,
        "consensus_score": consensus_score,
        "trend_score": trend_score,
        "similarity_score": similarity_score,
        "total_similar_cases": _normalizar_inteiro(
            metrics.get(
                "total_similar_cases",
            )
        ),
        "labeled_cases": _normalizar_inteiro(
            metrics.get(
                "survived_cases",
                0,
            )
        )
        + _normalizar_inteiro(
            metrics.get(
                "disappeared_cases",
                0,
            )
        ),
        "engines_available": _normalizar_inteiro(
            metadata.get(
                "engines_available",
            )
        ),
        "total_engines": max(
            1,
            _normalizar_inteiro(
                metadata.get(
                    "total_engines",
                    6,
                ),
                6,
            ),
        ),
        "machine_learning_available": bool(
            metadata.get(
                "machine_learning_available",
                False,
            )
        ),
    }


def _criar_componente(
    *,
    nome: str,
    score: float,
    peso: float,
    fonte: str,
    descricao: str,
    disponivel: bool = True,
    metadata: dict[str, Any] | None = None,
) -> DecisionComponent:
    """
    Cria um componente auditável da decisão.
    """

    score_limitado = limitar(
        score,
    )

    peso_limitado = max(
        0.0,
        normalizar_numero(
            peso,
        ),
    )

    contribuicao = (
        score_limitado
        * peso_limitado
        / 100
        if disponivel
        else 0.0
    )

    return DecisionComponent(
        name=nome,
        score=arredondar(
            score_limitado,
        ),
        weight=arredondar(
            peso_limitado,
        ),
        contribution=arredondar(
            contribuicao,
        ),
        source=fonte,
        available=disponivel,
        description=descricao,
        metadata=metadata or {},
    )


def _montar_componentes(
    dados: dict[str, Any],
) -> list[DecisionComponent]:
    """
    Monta os componentes utilizados no cálculo.
    """

    return [
        _criar_componente(
            nome="prediction",
            score=dados[
                "prediction_score"
            ],
            peso=35.0,
            fonte="PREDICTION_ENGINE",
            descricao=(
                "Força da previsão consolidada."
            ),
        ),
        _criar_componente(
            nome="opportunity",
            score=dados[
                "opportunity_score"
            ],
            peso=20.0,
            fonte="OPPORTUNITY_ENGINE",
            descricao=(
                "Qualidade financeira e matemática "
                "da oportunidade."
            ),
        ),
        _criar_componente(
            nome="risk_protection",
            score=(
                100
                - dados[
                    "risk_score"
                ]
            ),
            peso=15.0,
            fonte="RISK_ENGINE",
            descricao=(
                "Proteção calculada pelo inverso "
                "do Risk Score."
            ),
        ),
        _criar_componente(
            nome="volatility_protection",
            score=(
                100
                - dados[
                    "volatility_score"
                ]
            ),
            peso=10.0,
            fonte="VOLATILITY_ENGINE",
            descricao=(
                "Estabilidade calculada pelo inverso "
                "da volatilidade."
            ),
        ),
        _criar_componente(
            nome="consensus",
            score=dados[
                "consensus_score"
            ],
            peso=8.0,
            fonte="CONSENSUS_ENGINE",
            descricao=(
                "Alinhamento das casas."
            ),
        ),
        _criar_componente(
            nome="trend",
            score=dados[
                "trend_score"
            ],
            peso=5.0,
            fonte="TREND_ENGINE",
            descricao=(
                "Força da tendência atual."
            ),
        ),
        _criar_componente(
            nome="similarity",
            score=dados[
                "similarity_score"
            ],
            peso=7.0,
            fonte="SIMILARITY_ENGINE",
            descricao=(
                "Apoio de casos históricos semelhantes."
            ),
            disponivel=(
                dados[
                    "total_similar_cases"
                ]
                > 0
            ),
            metadata={
                "total_similar_cases": (
                    dados[
                        "total_similar_cases"
                    ]
                ),
                "labeled_cases": (
                    dados[
                        "labeled_cases"
                    ]
                ),
            },
        ),
    ]


def _montar_metricas(
    dados: dict[str, Any],
    *,
    stake_percent: float,
    urgency_score: float,
    confidence: str,
) -> DecisionMetrics:
    """
    Monta as métricas finais da decisão.
    """

    return DecisionMetrics(
        prediction_score=arredondar(
            dados["prediction_score"],
        ),
        survival_probability=arredondar(
            dados[
                "survival_probability"
            ],
        ),
        disappearance_probability=arredondar(
            dados[
                "disappearance_probability"
            ],
        ),
        improvement_probability=arredondar(
            dados[
                "improvement_probability"
            ],
        ),
        expected_profit_percent=arredondar(
            dados[
                "expected_profit_percent"
            ],
            4,
        ),
        estimated_lifetime_minutes=arredondar(
            dados[
                "estimated_lifetime_minutes"
            ],
            4,
        ),
        opportunity_score=arredondar(
            dados["opportunity_score"],
        ),
        risk_score=arredondar(
            dados["risk_score"],
        ),
        volatility_score=arredondar(
            dados["volatility_score"],
        ),
        consensus_score=arredondar(
            dados["consensus_score"],
        ),
        trend_score=arredondar(
            dados["trend_score"],
        ),
        similarity_score=arredondar(
            dados["similarity_score"],
        ),
        recommended_stake_percent=arredondar(
            stake_percent,
        ),
        urgency_score=arredondar(
            urgency_score,
        ),
        confidence_level=confidence,
    )


def analisar_decisao(
    surebet: dict[str, Any],
    *,
    forcar_recalculo: bool = False,
    prediction_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Executa o Decision Engine completo.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    prediction = _obter_ou_executar_previsao(
        surebet,
        forcar_recalculo=forcar_recalculo,
        prediction_kwargs=prediction_kwargs,
    )

    dados = _extrair_dados_decisao(
        surebet,
        prediction,
    )

    decision_score = calcular_decision_score(
        prediction_score=(
            dados["prediction_score"]
        ),
        opportunity_score=(
            dados["opportunity_score"]
        ),
        risk_score=(
            dados["risk_score"]
        ),
        volatility_score=(
            dados["volatility_score"]
        ),
        consensus_score=(
            dados["consensus_score"]
        ),
        trend_score=(
            dados["trend_score"]
        ),
        similarity_score=(
            dados["similarity_score"]
        ),
    )

    decision = decidir_acao(
        prediction_score=(
            dados["prediction_score"]
        ),
        survival_probability=(
            dados["survival_probability"]
        ),
        expected_profit_percent=(
            dados["expected_profit_percent"]
        ),
        risk_score=(
            dados["risk_score"]
        ),
        volatility_score=(
            dados["volatility_score"]
        ),
    )

    classification = classificar_decisao(
        decision_score,
    )

    priority = calcular_prioridade(
        decision_score,
    )

    urgency_score = calcular_urgencia(
        estimated_lifetime_minutes=(
            dados["estimated_lifetime_minutes"]
        ),
        survival_probability=(
            dados["survival_probability"]
        ),
    )

    stake_percent = recomendar_percentual_banca(
        decision_score=decision_score,
        risk_score=dados["risk_score"],
    )

    confidence = calcular_confianca_decisao(
        prediction_confidence=(
            dados[
                "prediction_confidence"
            ]
        ),
        engines_available=(
            dados["engines_available"]
        ),
        total_engines=(
            dados["total_engines"]
        ),
        total_similar_cases=(
            dados["total_similar_cases"]
        ),
        labeled_cases=(
            dados["labeled_cases"]
        ),
        machine_learning_available=(
            dados[
                "machine_learning_available"
            ]
        ),
    )

    status = obter_status_decisao(
        prediction_status=(
            dados["prediction_status"]
        ),
        decision_score=decision_score,
    )

    positive_factors = (
        gerar_fatores_positivos_decisao(
            prediction_score=(
                dados["prediction_score"]
            ),
            survival_probability=(
                dados["survival_probability"]
            ),
            expected_profit_percent=(
                dados["expected_profit_percent"]
            ),
            estimated_lifetime_minutes=(
                dados[
                    "estimated_lifetime_minutes"
                ]
            ),
            opportunity_score=(
                dados["opportunity_score"]
            ),
            risk_score=(
                dados["risk_score"]
            ),
            volatility_score=(
                dados["volatility_score"]
            ),
            consensus_score=(
                dados["consensus_score"]
            ),
            trend_score=(
                dados["trend_score"]
            ),
            similarity_score=(
                dados["similarity_score"]
            ),
        )
    )

    attention_factors = (
        gerar_fatores_atencao_decisao(
            prediction_score=(
                dados["prediction_score"]
            ),
            survival_probability=(
                dados["survival_probability"]
            ),
            disappearance_probability=(
                dados[
                    "disappearance_probability"
                ]
            ),
            expected_profit_percent=(
                dados["expected_profit_percent"]
            ),
            estimated_lifetime_minutes=(
                dados[
                    "estimated_lifetime_minutes"
                ]
            ),
            risk_score=(
                dados["risk_score"]
            ),
            volatility_score=(
                dados["volatility_score"]
            ),
            similarity_score=(
                dados["similarity_score"]
            ),
            total_similar_cases=(
                dados["total_similar_cases"]
            ),
            labeled_cases=(
                dados["labeled_cases"]
            ),
        )
    )

    metrics = _montar_metricas(
        dados,
        stake_percent=stake_percent,
        urgency_score=urgency_score,
        confidence=confidence,
    )

    components = _montar_componentes(
        dados,
    )

    resultado = DecisionResult(
        engine="DECISION_ENGINE",
        engine_version=(
            DECISION_ENGINE_VERSION
        ),
        status=status,
        decision=decision,
        score=arredondar(
            decision_score,
        ),
        classification=classification,
        confidence=confidence,
        priority=priority,
        summary=gerar_resumo_decisao(
            decision=decision,
            decision_score=decision_score,
            expected_profit_percent=(
                dados["expected_profit_percent"]
            ),
            survival_probability=(
                dados["survival_probability"]
            ),
        ),
        metrics=metrics,
        components=components,
        positive_factors=positive_factors,
        attention_factors=attention_factors,
        metadata={
            "surebet_id": surebet.get(
                "id",
                surebet.get(
                    "surebet_id",
                ),
            ),
            "jogo_id": surebet.get(
                "jogo_id",
            ),
            "mercado": _normalizar_texto(
                surebet.get(
                    "mercado",
                ),
            ),
            "prediction_status": (
                dados["prediction_status"]
            ),
            "prediction_confidence": (
                dados[
                    "prediction_confidence"
                ]
            ),
            "engines_available": (
                dados["engines_available"]
            ),
            "total_engines": (
                dados["total_engines"]
            ),
            "total_similar_cases": (
                dados[
                    "total_similar_cases"
                ]
            ),
            "labeled_cases": (
                dados["labeled_cases"]
            ),
            "machine_learning_available": (
                dados[
                    "machine_learning_available"
                ]
            ),
        },
    )

    resposta = resultado.to_dict()

    resposta["prediction_engine"] = {
        "status": prediction.get(
            "status",
        ),
        "score": prediction.get(
            "score",
        ),
        "classification": prediction.get(
            "classification",
        ),
        "confidence": prediction.get(
            "confidence",
        ),
        "summary": prediction.get(
            "summary",
        ),
    }

    return resposta


def analisar_decisao_segura(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o Decision Engine sem derrubar o scanner.
    """

    try:
        return analisar_decisao(
            surebet,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do "
            "Decision Engine.",
        )

        resultado = DecisionResult(
            engine="DECISION_ENGINE",
            engine_version=(
                DECISION_ENGINE_VERSION
            ),
            status=STATUS_ERRO,
            decision="AGUARDAR",
            score=0.0,
            classification="MUITO_BAIXA",
            confidence="MUITO_BAIXA",
            priority="BAIXA",
            summary=(
                "Não foi possível concluir a decisão."
            ),
            metrics=DecisionMetrics(),
            components=[],
            positive_factors=[],
            attention_factors=[
                "O Decision Engine encontrou um erro."
            ],
            metadata={
                "surebet_id": (
                    surebet.get(
                        "id",
                        surebet.get(
                            "surebet_id",
                        ),
                    )
                    if isinstance(
                        surebet,
                        dict,
                    )
                    else None
                ),
                "erro": str(
                    erro,
                ),
            },
        )

        return resultado.to_dict()


def executar_decision_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Nome público para o futuro Orchestrator.
    """

    return analisar_decisao(
        surebet,
        **kwargs,
    )


def executar_decision_engine_seguro(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Versão segura para integrações.
    """

    return analisar_decisao_segura(
        surebet,
        **kwargs,
    )


def obter_decision_score(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> float:
    """
    Retorna apenas o score da decisão.
    """

    resultado = analisar_decisao(
        surebet,
        **kwargs,
    )

    return normalizar_numero(
        resultado.get(
            "score",
        )
    )


def enriquecer_com_decision_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Adiciona a decisão sem remover campos existentes.
    """

    resultado = analisar_decisao_segura(
        surebet,
        **kwargs,
    )

    metrics = _normalizar_objeto(
        resultado.get(
            "metrics",
        )
    )

    return {
        **surebet,
        "decision_engine": resultado,
        "decision_engine_score": (
            resultado.get(
                "score",
                0.0,
            )
        ),
        "decision": resultado.get(
            "decision",
            "AGUARDAR",
        ),
        "decision_priority": resultado.get(
            "priority",
            "BAIXA",
        ),
        "decision_confidence": resultado.get(
            "confidence",
            "MUITO_BAIXA",
        ),
        "recommended_stake_percent": (
            metrics.get(
                "recommended_stake_percent",
                0.0,
            )
        ),
        "urgency_score": metrics.get(
            "urgency_score",
            0.0,
        ),
    }