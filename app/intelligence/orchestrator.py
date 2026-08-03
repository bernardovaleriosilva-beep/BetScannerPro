from __future__ import annotations

from copy import deepcopy

import logging
import math
import time
from datetime import datetime, timezone
from typing import Any, Callable

from app.intelligence.ai_cache import CACHE
from app.intelligence.engines.decision_engine import (
    analisar_decisao,
)
from app.intelligence.engines.prediction_engine import (
    analisar_previsao,
)
from app.intelligence.engines.recommendation_engine import (
    analisar_recomendacao,
)


LOGGER = logging.getLogger(__name__)

AI_ORCHESTRATOR_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_PARCIAL = "PARCIAL"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"
STATUS_ERRO = "ERRO"

DEFAULT_SIMILARITY_KWARGS: dict[str, Any] = {
    "score_minimo": 70.0,
    "top_k": 10,
}


def _agora_iso() -> str:
    """
    Retorna a data e hora atual em UTC.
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


def _normalizar_inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
    """
    Converte um valor em inteiro n├úo negativo.
    """

    try:
        numero = int(
            float(valor)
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
    Retorna somente dicion├írios v├ílidos.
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
    Retorna somente listas v├ílidas.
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
    Mant├®m um valor dentro de um intervalo.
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
    Normaliza e arredonda um n├║mero.
    """

    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _medir_execucao(
    funcao: Callable[[], dict[str, Any]],
) -> tuple[dict[str, Any], float]:
    """
    Executa uma fun├º├úo e mede a dura├º├úo em
    milissegundos.
    """

    inicio = time.perf_counter()

    resultado = funcao()

    duracao_ms = (
        time.perf_counter()
        - inicio
    ) * 1000

    return (
        resultado,
        duracao_ms,
    )


def _obter_status(
    resultado: dict[str, Any],
) -> str:
    """
    Obt├®m o status padronizado de um resultado.
    """

    return _normalizar_texto(
        resultado.get(
            "status",
        ),
        STATUS_DADOS_INSUFICIENTES,
    ).upper()


def _obter_metrics(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obt├®m o bloco de m├®tricas.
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
    Obt├®m o bloco de metadados.
    """

    return _normalizar_objeto(
        resultado.get(
            "metadata",
        )
    )


def _resumir_engine(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Produz um resumo padronizado de uma engine.
    """

    return {
        "status": _obter_status(
            resultado,
        ),
        "score": _arredondar(
            resultado.get(
                "score",
                0.0,
            )
        ),
        "classification": resultado.get(
            "classification",
        ),
        "confidence": resultado.get(
            "confidence",
        ),
        "summary": resultado.get(
            "summary",
        ),
    }


def _obter_engine_results(
    prediction: dict[str, Any],
) -> dict[str, Any]:
    """
    Obt├®m o resumo dos motores executados pelo
    Prediction Engine.
    """

    resultados = _normalizar_objeto(
        prediction.get(
            "engine_results",
        )
    )

    return {
        nome: dados
        for nome, dados in resultados.items()
        if isinstance(
            dados,
            dict,
        )
    }


def _contar_status_engines(
    engines: dict[str, Any],
) -> dict[str, int]:
    """
    Conta os status dos motores especializados.
    """

    contagem = {
        "total": 0,
        "ok": 0,
        "dados_insuficientes": 0,
        "sem_resultados": 0,
        "erro": 0,
        "outros": 0,
    }

    for resultado in engines.values():
        if not isinstance(
            resultado,
            dict,
        ):
            continue

        contagem["total"] += 1

        status = _normalizar_texto(
            resultado.get(
                "status",
            ),
            "SEM_DADOS",
        ).upper()

        if status == STATUS_OK:
            contagem["ok"] += 1

        elif status == STATUS_DADOS_INSUFICIENTES:
            contagem[
                "dados_insuficientes"
            ] += 1

        elif status == "SEM_RESULTADOS":
            contagem[
                "sem_resultados"
            ] += 1

        elif status == STATUS_ERRO:
            contagem["erro"] += 1

        else:
            contagem["outros"] += 1

    return contagem


def _definir_status_orchestrator(
    *,
    prediction_status: str,
    decision_status: str,
    recommendation_status: str,
    engine_counts: dict[str, int],
) -> str:
    """
    Define o status geral da orquestra├º├úo.
    """

    principais = {
        prediction_status,
        decision_status,
        recommendation_status,
    }

    if principais == {
        STATUS_ERRO,
    }:
        return STATUS_ERRO

    if STATUS_ERRO in principais:
        return STATUS_PARCIAL

    if engine_counts.get(
        "erro",
        0,
    ) > 0:
        return STATUS_PARCIAL

    if (
        prediction_status
        == STATUS_DADOS_INSUFICIENTES
        and decision_status
        == STATUS_DADOS_INSUFICIENTES
    ):
        return STATUS_DADOS_INSUFICIENTES

    if (
        prediction_status == STATUS_OK
        and decision_status == STATUS_OK
        and recommendation_status == STATUS_OK
    ):
        return STATUS_OK

    return STATUS_PARCIAL


def _obter_fatores_consolidados(
    prediction: dict[str, Any],
    decision: dict[str, Any],
    recommendation: dict[str, Any],
) -> dict[str, list[str]]:
    """
    Consolida fatores positivos e de aten├º├úo,
    removendo duplicidades.
    """

    positivos: list[str] = []
    atencao: list[str] = []

    for resultado in (
        prediction,
        decision,
        recommendation,
    ):
        for fator in _normalizar_lista(
            resultado.get(
                "positive_factors",
            )
        ):
            texto = str(
                fator or "",
            ).strip()

            if (
                texto
                and texto not in positivos
            ):
                positivos.append(
                    texto,
                )

        for fator in _normalizar_lista(
            resultado.get(
                "attention_factors",
            )
        ):
            texto = str(
                fator or "",
            ).strip()

            if (
                texto
                and texto not in atencao
            ):
                atencao.append(
                    texto,
                )

    for alerta in _normalizar_lista(
        recommendation.get(
            "operational_alerts",
        )
    ):
        texto = str(
            alerta or "",
        ).strip()

        if (
            texto
            and texto not in atencao
        ):
            atencao.append(
                texto,
            )

    return {
        "positive_factors": positivos,
        "attention_factors": atencao,
    }


def _obter_resumo_executivo(
    *,
    recommendation: dict[str, Any],
    decision: dict[str, Any],
    prediction: dict[str, Any],
) -> dict[str, Any]:
    """
    Gera o bloco principal consumido pelo dashboard.
    """

    recommendation_metrics = _obter_metrics(
        recommendation,
    )

    decision_metrics = _obter_metrics(
        decision,
    )

    prediction_metrics = _obter_metrics(
        prediction,
    )

    decision_name = _normalizar_texto(
        recommendation.get(
            "decision",
            decision.get(
                "decision",
                "AGUARDAR",
            ),
        ),
        "AGUARDAR",
    ).upper()

    return {
        "title": recommendation.get(
            "title",
            "Recomenda├º├úo indispon├¡vel",
        ),
        "decision": decision_name,
        "recommended_action": (
            recommendation.get(
                "recommended_action",
            )
        ),
        "overall_score": _arredondar(
            decision.get(
                "score",
                prediction.get(
                    "score",
                    0.0,
                ),
            )
        ),
        "prediction_score": _arredondar(
            prediction.get(
                "score",
                0.0,
            )
        ),
        "classification": (
            decision.get(
                "classification",
                prediction.get(
                    "classification",
                ),
            )
        ),
        "confidence": (
            recommendation.get(
                "confidence",
                decision.get(
                    "confidence",
                    prediction.get(
                        "confidence",
                    ),
                ),
            )
        ),
        "priority": recommendation.get(
            "priority",
            decision.get(
                "priority",
            ),
        ),
        "caution_level": (
            recommendation.get(
                "caution_level",
            )
        ),
        "survival_probability": _arredondar(
            recommendation_metrics.get(
                "survival_probability",
                decision_metrics.get(
                    "survival_probability",
                    prediction_metrics.get(
                        "survival_probability",
                        0.0,
                    ),
                ),
            )
        ),
        "disappearance_probability": _arredondar(
            recommendation_metrics.get(
                "disappearance_probability",
                prediction_metrics.get(
                    "disappearance_probability",
                    0.0,
                ),
            )
        ),
        "improvement_probability": _arredondar(
            recommendation_metrics.get(
                "improvement_probability",
                prediction_metrics.get(
                    "improvement_probability",
                    0.0,
                ),
            )
        ),
        "expected_profit_percent": _arredondar(
            recommendation_metrics.get(
                "expected_profit_percent",
                prediction_metrics.get(
                    "expected_profit_percent",
                    0.0,
                ),
            ),
            4,
        ),
        "estimated_lifetime_minutes": _arredondar(
            recommendation_metrics.get(
                "estimated_lifetime_minutes",
                prediction_metrics.get(
                    "estimated_lifetime_minutes",
                    0.0,
                ),
            ),
            4,
        ),
        "recommended_stake_percent": _arredondar(
            recommendation_metrics.get(
                "recommended_stake_percent",
                decision_metrics.get(
                    "recommended_stake_percent",
                    0.0,
                ),
            )
        ),
        "urgency_score": _arredondar(
            recommendation_metrics.get(
                "urgency_score",
                decision_metrics.get(
                    "urgency_score",
                    0.0,
                ),
            )
        ),
        "explanation": recommendation.get(
            "explanation",
            decision.get(
                "summary",
                prediction.get(
                    "summary",
                ),
            ),
        ),
        "next_steps": _normalizar_lista(
            recommendation.get(
                "next_steps",
            )
        ),
    }


def executar_orchestrator(
    surebet: dict[str, Any],
    *,
    forcar_recalculo: bool = False,
    similarity_kwargs: dict[str, Any] | None = None,
    usar_cache: bool = True,
) -> dict[str, Any]:
    """
    Executa toda a cadeia principal da IA 2.0.

    Fluxo:

    1. Prediction Engine.
    2. Decision Engine reaproveitando a previs├úo.
    3. Recommendation Engine reaproveitando a decis├úo.
    4. Consolida├º├úo para API e dashboard.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicion├írio.",
        )

    similarity_config = {
        **DEFAULT_SIMILARITY_KWARGS,
        **(
            similarity_kwargs
            or {}
        ),
    }

    cache_payload = {
        "surebet": surebet,
        "similarity_config": similarity_config,
        "orchestrator_version": (
            AI_ORCHESTRATOR_VERSION
        ),
    }

    cache_key = CACHE.build_key(
        cache_payload,
    )

    if (
        usar_cache
        and not forcar_recalculo
    ):
        resultado_cache = CACHE.get(
            cache_key,
        )

        if resultado_cache is not None:
            resposta_cache = deepcopy(
                resultado_cache,
            )

            execution = _normalizar_objeto(
                resposta_cache.get(
                    "execution",
                )
            )

            execution["cache"] = {
                "enabled": True,
                "hit": True,
                "key": cache_key,
                "stats": CACHE.stats(),
            }

            execution[
                "reused_prediction"
            ] = True

            execution[
                "reused_decision"
            ] = True

            resposta_cache[
                "execution"
            ] = execution

            resposta_cache[
                "generated_at"
            ] = _agora_iso()

            return resposta_cache

    inicio_total = time.perf_counter()

    iniciado_em = _agora_iso()

    prediction, prediction_ms = _medir_execucao(
        lambda: analisar_previsao(
            surebet,
            forcar_recalculo=(
                forcar_recalculo
            ),
            similarity_kwargs=(
                similarity_config
            ),
        )
    )

    surebet_com_prediction = {
        **surebet,
        "prediction_engine": prediction,
        "prediction_engine_score": (
            prediction.get(
                "score",
                0.0,
            )
        ),
    }

    decision, decision_ms = _medir_execucao(
        lambda: analisar_decisao(
            surebet_com_prediction,
            forcar_recalculo=False,
        )
    )

    surebet_com_decision = {
        **surebet_com_prediction,
        "decision_engine": decision,
        "decision_engine_score": (
            decision.get(
                "score",
                0.0,
            )
        ),
        "decision": decision.get(
            "decision",
            "AGUARDAR",
        ),
    }

    recommendation, recommendation_ms = _medir_execucao(
        lambda: analisar_recomendacao(
            surebet_com_decision,
            forcar_recalculo=False,
        )
    )

    engine_results = _obter_engine_results(
        prediction,
    )

    engine_counts = _contar_status_engines(
        engine_results,
    )

    prediction_status = _obter_status(
        prediction,
    )

    decision_status = _obter_status(
        decision,
    )

    recommendation_status = _obter_status(
        recommendation,
    )

    status = _definir_status_orchestrator(
        prediction_status=(
            prediction_status
        ),
        decision_status=(
            decision_status
        ),
        recommendation_status=(
            recommendation_status
        ),
        engine_counts=engine_counts,
    )

    fatores = _obter_fatores_consolidados(
        prediction,
        decision,
        recommendation,
    )

    executive_summary = _obter_resumo_executivo(
        recommendation=recommendation,
        decision=decision,
        prediction=prediction,
    )

    duracao_total_ms = (
        time.perf_counter()
        - inicio_total
    ) * 1000

    prediction_metadata = _obter_metadata(
        prediction,
    )

    resultado_final = {
        "orchestrator": "AI_ORCHESTRATOR",
        "version": AI_ORCHESTRATOR_VERSION,
        "status": status,
        "generated_at": _agora_iso(),
        "executive_summary": (
            executive_summary
        ),
        "overall_score": (
            executive_summary[
                "overall_score"
            ]
        ),
        "decision": (
            executive_summary[
                "decision"
            ]
        ),
        "confidence": (
            executive_summary[
                "confidence"
            ]
        ),
        "priority": (
            executive_summary[
                "priority"
            ]
        ),
        "recommendation": recommendation,
        "decision_analysis": decision,
        "prediction": prediction,
        "engines": engine_results,
        "factors": fatores,
        "execution": {
            "started_at": iniciado_em,
            "finished_at": _agora_iso(),
            "duration_ms": _arredondar(
                duracao_total_ms,
                4,
            ),
            "steps": {
                "prediction_engine_ms": (
                    _arredondar(
                        prediction_ms,
                        4,
                    )
                ),
                "decision_engine_ms": (
                    _arredondar(
                        decision_ms,
                        4,
                    )
                ),
                "recommendation_engine_ms": (
                    _arredondar(
                        recommendation_ms,
                        4,
                    )
                ),
            },
            "cache": {
                "enabled": usar_cache,
                "hit": False,
                "key": cache_key,
                "stats": CACHE.stats(),
            },
            "engine_counts": (
                engine_counts
            ),
            "engines_available": (
                _normalizar_inteiro(
                    prediction_metadata.get(
                        "engines_available",
                        engine_counts.get(
                            "total",
                            0,
                        ),
                    )
                )
            ),
            "total_engines": (
                _normalizar_inteiro(
                    prediction_metadata.get(
                        "total_engines",
                        engine_counts.get(
                            "total",
                            0,
                        ),
                    )
                )
            ),
            "machine_learning_available": (
                bool(
                    prediction_metadata.get(
                        "machine_learning_available",
                        False,
                    )
                )
            ),
            "reused_prediction": False,
            "reused_decision": False,
            "forced_recalculation": (
                forcar_recalculo
            ),
            "similarity_config": (
                similarity_config
            ),
        },
        "metadata": {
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
            "esporte": _normalizar_texto(
                surebet.get(
                    "esporte",
                ),
            ),
            "campeonato": _normalizar_texto(
                surebet.get(
                    "campeonato",
                ),
            ),
        },
        "disclaimer": (
            "O AI Orchestrator consolida resultados "
            "heur├¡sticos, estat├¡sticos, hist├│ricos e, "
            "quando dispon├¡vel, de Machine Learning. "
            "As an├ílises n├úo garantem lucro, aceita├º├úo "
            "das apostas ou perman├¬ncia das odds."
        ),
    }

    if usar_cache:
        CACHE.put(
            cache_key,
            deepcopy(
                resultado_final,
            ),
        )

        resultado_final[
            "execution"
        ][
            "cache"
        ][
            "stats"
        ] = CACHE.stats()

    return resultado_final


def executar_orchestrator_seguro(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o Orchestrator sem interromper o scanner
    em caso de falha inesperada.
    """

    try:
        return executar_orchestrator(
            surebet,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execu├º├úo do "
            "AI Orchestrator.",
        )

        return {
            "orchestrator": "AI_ORCHESTRATOR",
            "version": AI_ORCHESTRATOR_VERSION,
            "status": STATUS_ERRO,
            "generated_at": _agora_iso(),
            "executive_summary": {
                "title": (
                    "An├ílise indispon├¡vel"
                ),
                "decision": "AGUARDAR",
                "recommended_action": (
                    "Aguarde uma nova execu├º├úo "
                    "da intelig├¬ncia."
                ),
                "overall_score": 0.0,
                "prediction_score": 0.0,
                "classification": (
                    "MUITO_BAIXA"
                ),
                "confidence": (
                    "MUITO_BAIXA"
                ),
                "priority": "BAIXA",
                "caution_level": "ALTA",
                "survival_probability": 0.0,
                "disappearance_probability": 0.0,
                "improvement_probability": 0.0,
                "expected_profit_percent": 0.0,
                "estimated_lifetime_minutes": 0.0,
                "recommended_stake_percent": 0.0,
                "urgency_score": 0.0,
                "explanation": (
                    "N├úo foi poss├¡vel concluir "
                    "a an├ílise."
                ),
                "next_steps": [
                    "Aguarde a pr├│xima atualiza├º├úo.",
                ],
            },
            "overall_score": 0.0,
            "decision": "AGUARDAR",
            "confidence": "MUITO_BAIXA",
            "priority": "BAIXA",
            "recommendation": {},
            "decision_analysis": {},
            "prediction": {},
            "engines": {},
            "factors": {
                "positive_factors": [],
                "attention_factors": [
                    "O AI Orchestrator encontrou "
                    "um erro."
                ],
            },
            "execution": {
                "engine_counts": {
                    "total": 0,
                    "ok": 0,
                    "dados_insuficientes": 0,
                    "sem_resultados": 0,
                    "erro": 1,
                    "outros": 0,
                },
            },
            "metadata": {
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
        }


def analisar_com_ia(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Alias p├║blico em portugu├¬s.
    """

    return executar_orchestrator(
        surebet,
        **kwargs,
    )


def analisar_com_ia_seguro(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Alias seguro em portugu├¬s.
    """

    return executar_orchestrator_seguro(
        surebet,
        **kwargs,
    )


def enriquecer_com_ia(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Adiciona a an├ílise consolidada sem remover
    os campos existentes.
    """

    resultado = executar_orchestrator_seguro(
        surebet,
        **kwargs,
    )

    summary = _normalizar_objeto(
        resultado.get(
            "executive_summary",
        )
    )

    return {
        **surebet,
        "ai_orchestrator": resultado,
        "ai_overall_score": resultado.get(
            "overall_score",
            0.0,
        ),
        "ai_decision": resultado.get(
            "decision",
            "AGUARDAR",
        ),
        "ai_confidence": resultado.get(
            "confidence",
            "MUITO_BAIXA",
        ),
        "ai_priority": resultado.get(
            "priority",
            "BAIXA",
        ),
        "ai_recommendation": resultado.get(
            "recommendation",
            {},
        ),
        "recommended_stake_percent": (
            summary.get(
                "recommended_stake_percent",
                0.0,
            )
        ),
        "expected_profit_percent": (
            summary.get(
                "expected_profit_percent",
                0.0,
            )
        ),
        "estimated_lifetime_minutes": (
            summary.get(
                "estimated_lifetime_minutes",
                0.0,
            )
        ),
    }


class AIOrchestrator:
    """
    Interface orientada a objetos para uso pela API,
    scanner, jobs e futuros servi├ºos.
    """

    version = AI_ORCHESTRATOR_VERSION

    def __init__(
        self,
        *,
        similarity_kwargs: dict[str, Any] | None = None,
        safe_mode: bool = True,
    ) -> None:
        self.similarity_kwargs = {
            **DEFAULT_SIMILARITY_KWARGS,
            **(
                similarity_kwargs
                or {}
            ),
        }

        self.safe_mode = safe_mode

    def analyze(
        self,
        surebet: dict[str, Any],
        *,
        force_recalculation: bool = False,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """
        Executa a an├ílise consolidada.
        """

        funcao = (
            executar_orchestrator_seguro
            if self.safe_mode
            else executar_orchestrator
        )

        return funcao(
            surebet,
            forcar_recalculo=(
                force_recalculation
            ),
            similarity_kwargs=(
                self.similarity_kwargs
            ),
            usar_cache=use_cache,
        )

    def enrich(
        self,
        surebet: dict[str, Any],
        *,
        force_recalculation: bool = False,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """
        Enriquece uma surebet com a IA 2.0.
        """

        return enriquecer_com_ia(
            surebet,
            forcar_recalculo=(
                force_recalculation
            ),
            similarity_kwargs=(
                self.similarity_kwargs
            ),
            usar_cache=use_cache,
        )
