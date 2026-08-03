from __future__ import annotations

import logging
import math
from typing import Any

from app.intelligence.engines.decision_engine import (
    analisar_decisao,
    analisar_decisao_segura,
)


LOGGER = logging.getLogger(__name__)

RECOMMENDATION_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"
STATUS_ERRO = "ERRO"

ACAO_ENTRAR_AGORA = "ENTRAR_AGORA"
ACAO_OBSERVAR = "OBSERVAR"
ACAO_AGUARDAR = "AGUARDAR"
ACAO_DESCARTAR = "DESCARTAR"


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

    texto = str(valor or "").strip()

    return texto or padrao


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna apenas dicionários válidos.
    """

    if isinstance(valor, dict):
        return valor

    return {}


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    """
    Retorna apenas listas válidas.
    """

    if isinstance(valor, list):
        return valor

    return []


def _limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro de um intervalo.
    """

    numero = _normalizar_numero(valor)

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
        _normalizar_numero(valor),
        casas,
    )


def _obter_metrics(
    decision: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém as métricas do Decision Engine.
    """

    return _normalizar_objeto(
        decision.get("metrics")
    )


def _obter_metadata(
    decision: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém os metadados do Decision Engine.
    """

    return _normalizar_objeto(
        decision.get("metadata")
    )


def _obter_ou_executar_decisao(
    surebet: dict[str, Any],
    *,
    forcar_recalculo: bool,
    decision_kwargs: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    Reaproveita uma decisão existente ou executa
    o Decision Engine.
    """

    existente = _normalizar_objeto(
        surebet.get("decision_engine")
    )

    if existente and not forcar_recalculo:
        return existente

    return analisar_decisao(
        surebet,
        **(decision_kwargs or {}),
    )


def _obter_nivel_cautela(
    *,
    decision: str,
    risk_score: float,
    volatility_score: float,
    confidence: str,
) -> str:
    """
    Define o nível de cautela da recomendação.
    """

    acao = _normalizar_texto(
        decision,
        ACAO_AGUARDAR,
    ).upper()

    confianca = _normalizar_texto(
        confidence,
        "MUITO_BAIXA",
    ).upper()

    risco = _limitar(risk_score)
    volatilidade = _limitar(volatility_score)

    if acao == ACAO_DESCARTAR:
        return "MUITO_ALTA"

    if (
        risco >= 60
        or volatilidade >= 60
        or confianca in {"MUITO_BAIXA", "BAIXA"}
    ):
        return "ALTA"

    if (
        acao == ACAO_AGUARDAR
        or risco >= 35
        or volatilidade >= 35
        or confianca == "MEDIA"
    ):
        return "MODERADA"

    if acao == ACAO_OBSERVAR:
        return "BAIXA"

    return "MUITO_BAIXA"


def _obter_titulo(
    decision: str,
) -> str:
    """
    Gera o título principal da recomendação.
    """

    acao = _normalizar_texto(
        decision,
        ACAO_AGUARDAR,
    ).upper()

    mapa = {
        ACAO_ENTRAR_AGORA: (
            "Oportunidade pronta para entrada"
        ),
        ACAO_OBSERVAR: (
            "Oportunidade favorável para observação"
        ),
        ACAO_AGUARDAR: (
            "Aguarde melhores condições"
        ),
        ACAO_DESCARTAR: (
            "Oportunidade não recomendada"
        ),
    }

    return mapa.get(
        acao,
        "Recomendação indisponível",
    )


def _obter_acao_sugerida(
    decision: str,
) -> str:
    """
    Converte a decisão técnica em ação legível.
    """

    acao = _normalizar_texto(
        decision,
        ACAO_AGUARDAR,
    ).upper()

    mapa = {
        ACAO_ENTRAR_AGORA: (
            "Considere executar a oportunidade agora, "
            "após confirmar que todas as odds permanecem disponíveis."
        ),
        ACAO_OBSERVAR: (
            "Mantenha a oportunidade sob observação "
            "e aguarde uma confirmação adicional antes da entrada."
        ),
        ACAO_AGUARDAR: (
            "Não execute neste momento. Aguarde novas atualizações "
            "de odds, risco e tendência."
        ),
        ACAO_DESCARTAR: (
            "Evite executar a oportunidade nas condições atuais."
        ),
    }

    return mapa.get(
        acao,
        "Aguarde uma nova análise.",
    )


def _gerar_explicacao(
    *,
    decision: str,
    decision_score: float,
    confidence: str,
    survival_probability: float,
    expected_profit_percent: float,
    estimated_lifetime_minutes: float,
) -> str:
    """
    Gera uma explicação curta para o dashboard.
    """

    acao = _normalizar_texto(
        decision,
        ACAO_AGUARDAR,
    ).upper()

    score = _arredondar(
        decision_score,
    )

    sobrevivencia = _arredondar(
        survival_probability,
    )

    lucro = _arredondar(
        expected_profit_percent,
        4,
    )

    tempo = _arredondar(
        estimated_lifetime_minutes,
        2,
    )

    confianca = _normalizar_texto(
        confidence,
        "SEM_DADOS",
    )

    if acao == ACAO_ENTRAR_AGORA:
        return (
            f"O Decision Score é {score}, com confiança {confianca}. "
            f"A sobrevivência estimada é {sobrevivencia}%, "
            f"o lucro esperado é {lucro}% e o tempo estimado "
            f"de vida é {tempo} minutos."
        )

    if acao == ACAO_OBSERVAR:
        return (
            f"O cenário é favorável, com Decision Score de {score} "
            f"e sobrevivência estimada em {sobrevivencia}%. "
            "Ainda existem fatores que justificam acompanhamento "
            "antes da execução."
        )

    if acao == ACAO_AGUARDAR:
        return (
            f"O Decision Score atual é {score}. "
            "Os indicadores ainda não oferecem suporte suficiente "
            "para uma entrada segura."
        )

    return (
        f"O Decision Score atual é {score}, indicando cenário "
        "desfavorável para execução."
    )


def _gerar_proximos_passos(
    *,
    decision: str,
    estimated_lifetime_minutes: float,
    attention_factors: list[str],
) -> list[str]:
    """
    Gera próximos passos operacionais.
    """

    acao = _normalizar_texto(
        decision,
        ACAO_AGUARDAR,
    ).upper()

    passos: list[str] = []

    if acao == ACAO_ENTRAR_AGORA:
        passos.extend(
            [
                "Confirme as odds diretamente nas casas.",
                "Confira limites, saldo e aceitação das apostas.",
                "Execute todas as apostas com o menor intervalo possível.",
                "Registre os valores efetivamente aceitos.",
            ]
        )

    elif acao == ACAO_OBSERVAR:
        passos.extend(
            [
                "Acompanhe a próxima atualização das odds.",
                "Verifique se o lucro permanece positivo.",
                "Observe mudanças no Risk Score e na volatilidade.",
                "Reavalie a oportunidade antes de executar.",
            ]
        )

    elif acao == ACAO_AGUARDAR:
        passos.extend(
            [
                "Aguarde novas coletas do scanner.",
                "Não comprometa a banca neste momento.",
                "Reavalie quando houver melhora no Prediction Score.",
            ]
        )

    else:
        passos.extend(
            [
                "Remova a oportunidade da fila operacional.",
                "Mantenha apenas o registro histórico para aprendizado.",
            ]
        )

    if (
        estimated_lifetime_minutes > 0
        and estimated_lifetime_minutes <= 5
    ):
        passos.insert(
            0,
            "A oportunidade pode mudar rapidamente; faça a conferência imediatamente.",
        )

    if attention_factors:
        passos.append(
            "Revise os fatores de atenção antes de qualquer ação."
        )

    return passos


def _gerar_alertas_operacionais(
    *,
    risk_score: float,
    volatility_score: float,
    estimated_lifetime_minutes: float,
    confidence: str,
    recommended_stake_percent: float,
) -> list[str]:
    """
    Gera alertas operacionais adicionais.
    """

    alertas: list[str] = []

    if risk_score >= 40:
        alertas.append(
            "O risco está em nível moderado ou elevado."
        )

    if volatility_score >= 40:
        alertas.append(
            "As odds podem mudar rapidamente."
        )

    if (
        estimated_lifetime_minutes > 0
        and estimated_lifetime_minutes < 5
    ):
        alertas.append(
            "A janela estimada de execução é curta."
        )

    if _normalizar_texto(
        confidence,
        "",
    ).upper() in {
        "MUITO_BAIXA",
        "BAIXA",
    }:
        alertas.append(
            "A confiança da recomendação está baixa."
        )

    if recommended_stake_percent > 8:
        alertas.append(
            "O percentual sugerido de banca está elevado; "
            "aplique seu próprio limite de exposição."
        )

    return alertas


def analisar_recomendacao(
    surebet: dict[str, Any],
    *,
    forcar_recalculo: bool = False,
    decision_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Executa o Recommendation Engine.

    O motor converte o resultado técnico do
    Decision Engine em uma recomendação clara
    e pronta para o dashboard.
    """

    if not isinstance(surebet, dict):
        raise TypeError(
            "A surebet deve ser um dicionário."
        )

    decision_result = _obter_ou_executar_decisao(
        surebet,
        forcar_recalculo=forcar_recalculo,
        decision_kwargs=decision_kwargs,
    )

    metrics = _obter_metrics(
        decision_result,
    )

    metadata_decision = _obter_metadata(
        decision_result,
    )

    status_decision = _normalizar_texto(
        decision_result.get("status"),
        STATUS_DADOS_INSUFICIENTES,
    ).upper()

    decision = _normalizar_texto(
        decision_result.get("decision"),
        ACAO_AGUARDAR,
    ).upper()

    decision_score = _limitar(
        decision_result.get("score")
    )

    classification = _normalizar_texto(
        decision_result.get("classification"),
        "MUITO_BAIXA",
    )

    confidence = _normalizar_texto(
        decision_result.get("confidence"),
        "MUITO_BAIXA",
    )

    priority = _normalizar_texto(
        decision_result.get("priority"),
        "BAIXA",
    )

    survival_probability = _limitar(
        metrics.get("survival_probability")
    )

    disappearance_probability = _limitar(
        metrics.get("disappearance_probability")
    )

    improvement_probability = _limitar(
        metrics.get("improvement_probability")
    )

    expected_profit_percent = _normalizar_numero(
        metrics.get("expected_profit_percent")
    )

    estimated_lifetime_minutes = max(
        0.0,
        _normalizar_numero(
            metrics.get("estimated_lifetime_minutes")
        ),
    )

    risk_score = _limitar(
        metrics.get("risk_score")
    )

    volatility_score = _limitar(
        metrics.get("volatility_score")
    )

    recommended_stake_percent = _limitar(
        metrics.get("recommended_stake_percent"),
        0.0,
        100.0,
    )

    urgency_score = _limitar(
        metrics.get("urgency_score")
    )

    positive_factors = [
        str(item)
        for item in _normalizar_lista(
            decision_result.get("positive_factors")
        )
        if str(item).strip()
    ]

    attention_factors = [
        str(item)
        for item in _normalizar_lista(
            decision_result.get("attention_factors")
        )
        if str(item).strip()
    ]

    caution_level = _obter_nivel_cautela(
        decision=decision,
        risk_score=risk_score,
        volatility_score=volatility_score,
        confidence=confidence,
    )

    operational_alerts = _gerar_alertas_operacionais(
        risk_score=risk_score,
        volatility_score=volatility_score,
        estimated_lifetime_minutes=(
            estimated_lifetime_minutes
        ),
        confidence=confidence,
        recommended_stake_percent=(
            recommended_stake_percent
        ),
    )

    status = (
        STATUS_OK
        if status_decision == STATUS_OK
        else status_decision
    )

    return {
        "engine": "RECOMMENDATION_ENGINE",
        "engine_version": (
            RECOMMENDATION_ENGINE_VERSION
        ),
        "status": status,
        "title": _obter_titulo(
            decision,
        ),
        "decision": decision,
        "recommended_action": (
            _obter_acao_sugerida(
                decision,
            )
        ),
        "score": _arredondar(
            decision_score,
        ),
        "classification": classification,
        "confidence": confidence,
        "priority": priority,
        "caution_level": caution_level,
        "explanation": _gerar_explicacao(
            decision=decision,
            decision_score=decision_score,
            confidence=confidence,
            survival_probability=(
                survival_probability
            ),
            expected_profit_percent=(
                expected_profit_percent
            ),
            estimated_lifetime_minutes=(
                estimated_lifetime_minutes
            ),
        ),
        "metrics": {
            "decision_score": _arredondar(
                decision_score,
            ),
            "survival_probability": _arredondar(
                survival_probability,
            ),
            "disappearance_probability": _arredondar(
                disappearance_probability,
            ),
            "improvement_probability": _arredondar(
                improvement_probability,
            ),
            "expected_profit_percent": _arredondar(
                expected_profit_percent,
                4,
            ),
            "estimated_lifetime_minutes": _arredondar(
                estimated_lifetime_minutes,
                4,
            ),
            "risk_score": _arredondar(
                risk_score,
            ),
            "volatility_score": _arredondar(
                volatility_score,
            ),
            "recommended_stake_percent": _arredondar(
                recommended_stake_percent,
            ),
            "urgency_score": _arredondar(
                urgency_score,
            ),
        },
        "positive_factors": positive_factors,
        "attention_factors": attention_factors,
        "operational_alerts": operational_alerts,
        "next_steps": _gerar_proximos_passos(
            decision=decision,
            estimated_lifetime_minutes=(
                estimated_lifetime_minutes
            ),
            attention_factors=attention_factors,
        ),
        "metadata": {
            "surebet_id": surebet.get(
                "id",
                surebet.get("surebet_id"),
            ),
            "jogo_id": surebet.get("jogo_id"),
            "mercado": _normalizar_texto(
                surebet.get("mercado"),
            ),
            "decision_engine_status": (
                status_decision
            ),
            "engines_available": (
                metadata_decision.get(
                    "engines_available"
                )
            ),
            "total_engines": (
                metadata_decision.get(
                    "total_engines"
                )
            ),
            "machine_learning_available": (
                metadata_decision.get(
                    "machine_learning_available"
                )
            ),
        },
        "decision_engine": {
            "status": status_decision,
            "decision": decision,
            "score": _arredondar(
                decision_score,
            ),
            "classification": classification,
            "confidence": confidence,
            "priority": priority,
            "summary": decision_result.get(
                "summary"
            ),
        },
        "disclaimer": (
            "A recomendação traduz os resultados técnicos "
            "dos motores do BetScanner. Ela não garante lucro, "
            "aceitação das apostas ou permanência das odds. "
            "Sempre confirme os dados diretamente nas casas."
        ),
    }


def analisar_recomendacao_segura(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o motor sem interromper o scanner.
    """

    try:
        return analisar_recomendacao(
            surebet,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do "
            "Recommendation Engine."
        )

        return {
            "engine": "RECOMMENDATION_ENGINE",
            "engine_version": (
                RECOMMENDATION_ENGINE_VERSION
            ),
            "status": STATUS_ERRO,
            "title": "Recomendação indisponível",
            "decision": ACAO_AGUARDAR,
            "recommended_action": (
                "Aguarde uma nova análise."
            ),
            "score": 0.0,
            "classification": "MUITO_BAIXA",
            "confidence": "MUITO_BAIXA",
            "priority": "BAIXA",
            "caution_level": "ALTA",
            "explanation": (
                "Não foi possível gerar a recomendação."
            ),
            "metrics": {},
            "positive_factors": [],
            "attention_factors": [
                "O Recommendation Engine encontrou um erro."
            ],
            "operational_alerts": [],
            "next_steps": [
                "Aguarde a próxima atualização do sistema."
            ],
            "metadata": {
                "surebet_id": (
                    surebet.get(
                        "id",
                        surebet.get("surebet_id"),
                    )
                    if isinstance(surebet, dict)
                    else None
                ),
                "erro": str(erro),
            },
        }


def executar_recommendation_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Nome público para o futuro Orchestrator.
    """

    return analisar_recomendacao(
        surebet,
        **kwargs,
    )


def executar_recommendation_engine_seguro(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Versão segura para integrações.
    """

    return analisar_recomendacao_segura(
        surebet,
        **kwargs,
    )


def enriquecer_com_recommendation_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Adiciona a recomendação sem remover
    os campos existentes.
    """

    resultado = analisar_recomendacao_segura(
        surebet,
        **kwargs,
    )

    return {
        **surebet,
        "recommendation_engine": resultado,
        "recommendation_title": resultado.get(
            "title",
        ),
        "recommended_action": resultado.get(
            "recommended_action",
        ),
        "recommendation_confidence": resultado.get(
            "confidence",
        ),
        "recommendation_priority": resultado.get(
            "priority",
        ),
        "recommendation_caution_level": resultado.get(
            "caution_level",
        ),
    }