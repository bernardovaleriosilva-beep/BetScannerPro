from __future__ import annotations

import logging
import math
from typing import Any, Callable

from app.intelligence.engines.consensus_engine import (
    analisar_consenso,
)
from app.intelligence.engines.opportunity_engine import (
    analisar_oportunidade,
)
from app.intelligence.engines.prediction_models import (
    PredictionComponent,
    PredictionMetrics,
    PredictionResult,
)
from app.intelligence.engines.prediction_rules import (
    arredondar,
    calcular_confianca,
    calcular_prediction_score,
    calcular_probabilidade_desaparecimento,
    calcular_probabilidade_melhoria,
    calcular_probabilidade_sobrevivencia,
    classificar_previsao,
    estimar_lucro_esperado,
    estimar_tempo_vida_minutos,
    gerar_fatores_atencao,
    gerar_fatores_positivos,
    gerar_resumo_previsao,
    limitar,
    normalizar_inteiro,
    normalizar_numero,
    obter_status_previsao,
)
from app.intelligence.engines.risk_engine import (
    analisar_risco,
)
from app.intelligence.engines.similarity_engine import (
    analisar_similaridade_segura,
)
from app.intelligence.engines.trend_engine import (
    analisar_tendencia,
)
from app.intelligence.engines.volatility_engine import (
    analisar_volatilidade,
)

from app.ml.predictor import prever_surebet

LOGGER = logging.getLogger(__name__)

PREDICTION_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"
STATUS_ERRO = "ERRO"

ENGINE_KEYS: tuple[str, ...] = (
    "opportunity_engine",
    "risk_engine",
    "volatility_engine",
    "consensus_engine",
    "trend_engine",
    "similarity_engine",
)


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


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte representações comuns em booleano.
    """

    if isinstance(
        valor,
        bool,
    ):
        return valor

    if isinstance(
        valor,
        str,
    ):
        return valor.strip().lower() in {
            "1",
            "true",
            "sim",
            "yes",
            "ativo",
            "ativa",
        }

    return bool(
        valor,
    )


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna somente dicionários válidos.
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
    Retorna somente listas válidas.
    """

    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _numero_opcional(
    valor: Any,
) -> float | None:
    """
    Converte um valor em número finito ou None.
    """

    if valor is None:
        return None

    try:
        numero = float(
            valor,
        )
    except (
        TypeError,
        ValueError,
    ):
        return None

    if not math.isfinite(
        numero,
    ):
        return None

    return numero


def _primeiro_numero(
    *valores: Any,
    padrao: float = 0.0,
) -> float:
    """
    Retorna o primeiro número finito encontrado.
    """

    for valor in valores:
        numero = _numero_opcional(
            valor,
        )

        if numero is not None:
            return numero

    return padrao


def _obter_metrics(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o bloco metrics de uma engine.
    """

    return _normalizar_objeto(
        resultado.get(
            "metrics",
        )
    )


def _obter_status_engine(
    resultado: dict[str, Any],
) -> str:
    """
    Obtém o status padronizado de uma engine.
    """

    return _normalizar_texto(
        resultado.get(
            "status",
        ),
        STATUS_DADOS_INSUFICIENTES,
    ).upper()


def _engine_disponivel(
    resultado: dict[str, Any],
) -> bool:
    """
    Verifica se uma engine gerou dados utilizáveis.
    """

    if not resultado:
        return False

    return _obter_status_engine(
        resultado,
    ) in {
        STATUS_OK,
        "DADOS_INSUFICIENTES",
        "SEM_RESULTADOS",
    }


def _obter_score_engine(
    surebet: dict[str, Any],
    resultado: dict[str, Any],
    *,
    chave_direta: str,
    chave_alternativa: str | None = None,
) -> float:
    """
    Obtém o score por campo direto ou resultado
    completo da engine.
    """

    valores: list[Any] = [
        surebet.get(
            chave_direta,
        ),
        resultado.get(
            "score",
        ),
    ]

    if chave_alternativa:
        valores.append(
            surebet.get(
                chave_alternativa,
            )
        )

    return limitar(
        _primeiro_numero(
            *valores,
            padrao=0.0,
        )
    )


def _executar_engine_segura(
    *,
    nome: str,
    funcao: Callable[..., dict[str, Any]],
    surebet: dict[str, Any],
    kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Executa uma engine sem interromper a previsão
    quando ocorrer uma falha isolada.
    """

    try:
        resultado = funcao(
            surebet,
            **(
                kwargs
                or {}
            ),
        )

        if isinstance(
            resultado,
            dict,
        ):
            return resultado

        return {
            "engine": nome,
            "status": STATUS_ERRO,
            "score": 0.0,
            "erro": (
                "A engine retornou um formato "
                "inválido."
            ),
        }

    except Exception as erro:
        LOGGER.exception(
            "Erro ao executar %s no "
            "Prediction Engine.",
            nome,
        )

        return {
            "engine": nome,
            "status": STATUS_ERRO,
            "score": 0.0,
            "erro": str(
                erro,
            ),
        }


def _obter_ou_executar_engine(
    surebet: dict[str, Any],
    *,
    chave: str,
    nome: str,
    funcao: Callable[..., dict[str, Any]],
    kwargs: dict[str, Any] | None = None,
    forcar_recalculo: bool = False,
) -> dict[str, Any]:
    """
    Reaproveita uma análise existente ou executa
    novamente a engine.
    """

    existente = _normalizar_objeto(
        surebet.get(
            chave,
        )
    )

    if (
        existente
        and not forcar_recalculo
    ):
        return existente

    return _executar_engine_segura(
        nome=nome,
        funcao=funcao,
        surebet=surebet,
        kwargs=kwargs,
    )


def _coletar_resultados_engines(
    surebet: dict[str, Any],
    *,
    forcar_recalculo: bool = False,
    similarity_kwargs: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """
    Obtém todas as análises necessárias para a
    previsão consolidada.
    """

    opportunity = _obter_ou_executar_engine(
        surebet,
        chave="opportunity_engine",
        nome="OPPORTUNITY_ENGINE",
        funcao=analisar_oportunidade,
        forcar_recalculo=forcar_recalculo,
    )

    surebet_com_opportunity = {
        **surebet,
        "opportunity_engine": opportunity,
        "opportunity_engine_score": (
            opportunity.get(
                "score",
                0.0,
            )
        ),
    }

    risk = _obter_ou_executar_engine(
        surebet_com_opportunity,
        chave="risk_engine",
        nome="RISK_ENGINE",
        funcao=analisar_risco,
        forcar_recalculo=forcar_recalculo,
    )

    surebet_com_risk = {
        **surebet_com_opportunity,
        "risk_engine": risk,
        "risk_engine_score": risk.get(
            "score",
            0.0,
        ),
    }

    volatility = _obter_ou_executar_engine(
        surebet_com_risk,
        chave="volatility_engine",
        nome="VOLATILITY_ENGINE",
        funcao=analisar_volatilidade,
        forcar_recalculo=forcar_recalculo,
    )

    consensus = _obter_ou_executar_engine(
        surebet_com_risk,
        chave="consensus_engine",
        nome="CONSENSUS_ENGINE",
        funcao=analisar_consenso,
        forcar_recalculo=forcar_recalculo,
    )

    trend = _obter_ou_executar_engine(
        surebet_com_risk,
        chave="trend_engine",
        nome="TREND_ENGINE",
        funcao=analisar_tendencia,
        forcar_recalculo=forcar_recalculo,
    )

    surebet_com_engines = {
        **surebet_com_risk,
        "volatility_engine": volatility,
        "volatility_engine_score": (
            volatility.get(
                "score",
                0.0,
            )
        ),
        "consensus_engine": consensus,
        "consensus_engine_score": (
            consensus.get(
                "score",
                0.0,
            )
        ),
        "trend_engine": trend,
        "trend_engine_score": trend.get(
            "score",
            0.0,
        ),
        "trend_engine_directional_score": (
            trend.get(
                "directional_score",
                0.0,
            )
        ),
    }

    similarity = _obter_ou_executar_engine(
        surebet_com_engines,
        chave="similarity_engine",
        nome="SIMILARITY_ENGINE",
        funcao=analisar_similaridade_segura,
        kwargs=similarity_kwargs,
        forcar_recalculo=forcar_recalculo,
    )

    return {
        "opportunity_engine": opportunity,
        "risk_engine": risk,
        "volatility_engine": volatility,
        "consensus_engine": consensus,
        "trend_engine": trend,
        "similarity_engine": similarity,
    }


def _obter_previsao_ml(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém uma previsão de Machine Learning.

    Primeiro reaproveita uma previsão já existente.
    Caso contrário, executa o predictor oficial,
    compatível com o modelo, schema e metadados
    promovidos pelo Auto Trainer.
    """

    candidatos = (
        surebet.get(
            "ml_prediction",
        ),
        surebet.get(
            "machine_learning_prediction",
        ),
        surebet.get(
            "model_prediction",
        ),
        surebet.get(
            "predictor_result",
        ),
    )

    for candidato in candidatos:
        objeto = _normalizar_objeto(
            candidato,
        )

        if objeto:
            return objeto

    try:
        resultado = prever_surebet(
            surebet,
            falhar_sem_modelo=False,
        )

        if isinstance(
            resultado,
            dict,
        ):
            return resultado

    except Exception as erro:
        LOGGER.exception(
            "Erro ao executar o predictor de "
            "Machine Learning."
        )

        return {
            "status": "ERRO_INFERENCIA",
            "model_available": False,
            "probabilidade_sobrevivencia": None,
            "probabilidade_desaparecimento": None,
            "confianca": "SEM_DADOS",
            "erro": str(
                erro,
            ),
        }

    return {}


def _obter_probabilidade_ml(
    previsao_ml: dict[str, Any],
) -> float | None:
    """
    Extrai a probabilidade de sobrevivência
    produzida pelo predictor oficial.
    """

    status = _normalizar_texto(
        previsao_ml.get(
            "status",
        ),
        "MODELO_INDISPONIVEL",
    ).upper()

    model_available = _normalizar_booleano(
        previsao_ml.get(
            "model_available",
            previsao_ml.get(
                "predicted",
                False,
            ),
        )
    )

    if (
        status != STATUS_OK
        or not model_available
    ):
        return None

    candidatos = (
        previsao_ml.get(
            "probabilidade_sobrevivencia",
        ),
        previsao_ml.get(
            "survival_probability",
        ),
        previsao_ml.get(
            "probability",
        ),
        previsao_ml.get(
            "score",
        ),
    )

    for candidato in candidatos:
        numero = _numero_opcional(
            candidato,
        )

        if numero is None:
            continue

        if 0 <= numero <= 1:
            numero *= 100

        return limitar(
            numero,
        )

    return None


def _obter_confianca_ml(
    previsao_ml: dict[str, Any],
) -> float:
    """
    Extrai a confiança numérica do modelo.

    Aceita tanto valores numéricos quanto
    classificações textuais.
    """

    candidatos_numericos = (
        previsao_ml.get(
            "confidence_percent",
        ),
        previsao_ml.get(
            "confianca_percentual",
        ),
    )

    for candidato in candidatos_numericos:
        numero = _numero_opcional(
            candidato,
        )

        if numero is None:
            continue

        if 0 <= numero <= 1:
            numero *= 100

        return limitar(
            numero,
        )

    texto = _normalizar_texto(
        previsao_ml.get(
            "confianca",
            previsao_ml.get(
                "confidence",
            ),
        ),
        "SEM_DADOS",
    ).upper()

    mapa = {
        "MUITO_ALTA": 95.0,
        "ALTA": 80.0,
        "MEDIA": 60.0,
        "MÉDIA": 60.0,
        "BAIXA": 35.0,
        "MUITO_BAIXA": 15.0,
        "SEM_DADOS": 0.0,
    }

    return mapa.get(
        texto,
        0.0,
    )


def _obter_lucro_atual(
    surebet: dict[str, Any],
    opportunity: dict[str, Any],
) -> float:
    """
    Obtém ou calcula o lucro percentual atual.
    """

    metrics = _obter_metrics(
        opportunity,
    )

    lucro = _primeiro_numero(
        surebet.get(
            "lucro_percentual",
        ),
        metrics.get(
            "lucro_percentual",
        ),
        padrao=0.0,
    )

    if lucro != 0:
        return lucro

    investimento = normalizar_numero(
        surebet.get(
            "investimento_total",
        )
    )

    retorno = normalizar_numero(
        surebet.get(
            "retorno_garantido",
        )
    )

    if investimento <= 0:
        return 0.0

    return (
        (
            retorno
            - investimento
        )
        / investimento
    ) * 100


def _extrair_dados_engines(
    surebet: dict[str, Any],
    resultados: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """
    Extrai todos os valores necessários para as
    regras do Prediction Engine.
    """

    opportunity = resultados[
        "opportunity_engine"
    ]

    risk = resultados[
        "risk_engine"
    ]

    volatility = resultados[
        "volatility_engine"
    ]

    consensus = resultados[
        "consensus_engine"
    ]

    trend = resultados[
        "trend_engine"
    ]

    similarity = resultados[
        "similarity_engine"
    ]

    risk_metrics = _obter_metrics(
        risk,
    )

    trend_metrics = _obter_metrics(
        trend,
    )

    similarity_metrics = _obter_metrics(
        similarity,
    )

    opportunity_score = _obter_score_engine(
        surebet,
        opportunity,
        chave_direta=(
            "opportunity_engine_score"
        ),
        chave_alternativa=(
            "opportunity_score"
        ),
    )

    risk_score = _obter_score_engine(
        surebet,
        risk,
        chave_direta="risk_engine_score",
    )

    volatility_score = _obter_score_engine(
        surebet,
        volatility,
        chave_direta=(
            "volatility_engine_score"
        ),
    )

    consensus_score = _obter_score_engine(
        surebet,
        consensus,
        chave_direta=(
            "consensus_engine_score"
        ),
    )

    trend_score = _obter_score_engine(
        surebet,
        trend,
        chave_direta="trend_engine_score",
    )

    trend_directional_score = (
        _primeiro_numero(
            surebet.get(
                "trend_engine_directional_score",
            ),
            trend.get(
                "directional_score",
            ),
            padrao=0.0,
        )
    )

    similarity_score = _obter_score_engine(
        surebet,
        similarity,
        chave_direta=(
            "similarity_engine_score"
        ),
    )

    historical_survival_rate = (
        _numero_opcional(
            similarity_metrics.get(
                "historical_survival_rate",
            )
        )
    )

    total_similar_cases = normalizar_inteiro(
        similarity_metrics.get(
            "similar_cases",
        )
    )

    labeled_cases = normalizar_inteiro(
        similarity_metrics.get(
            "labeled_cases",
        )
    )

    survived_cases = normalizar_inteiro(
        similarity_metrics.get(
            "survived_cases",
        )
    )

    disappeared_cases = normalizar_inteiro(
        similarity_metrics.get(
            "disappeared_cases",
        )
    )

    historical_average_minutes = (
        _numero_opcional(
            similarity_metrics.get(
                "average_survival_minutes",
            )
        )
    )

    historical_average_profit = (
        _numero_opcional(
            similarity_metrics.get(
                "average_final_profit",
            )
        )
    )

    engines_available = sum(
        1
        for resultado in resultados.values()
        if _engine_disponivel(
            resultado,
        )
    )

    return {
        "opportunity_score": opportunity_score,
        "risk_score": risk_score,
        "volatility_score": volatility_score,
        "consensus_score": consensus_score,
        "trend_score": trend_score,
        "trend_directional_score": (
            trend_directional_score
        ),
        "similarity_score": similarity_score,
        "historical_survival_rate": (
            historical_survival_rate
        ),
        "total_similar_cases": (
            total_similar_cases
        ),
        "labeled_cases": labeled_cases,
        "survived_cases": survived_cases,
        "disappeared_cases": (
            disappeared_cases
        ),
        "historical_average_minutes": (
            historical_average_minutes
        ),
        "historical_average_profit": (
            historical_average_profit
        ),
        "engines_available": (
            engines_available
        ),
        "current_profit_percent": (
            _obter_lucro_atual(
                surebet,
                opportunity,
            )
        ),
        "risk_survival_probability": (
            _numero_opcional(
                risk_metrics.get(
                    "survival_probability",
                )
            )
        ),
        "risk_disappearance_probability": (
            _numero_opcional(
                risk_metrics.get(
                    "disappearance_probability",
                )
            )
        ),
        "trend_consensus": (
            normalizar_numero(
                trend_metrics.get(
                    "consenso_direcional",
                )
            )
        ),
    }


def _criar_componente(
    *,
    nome: str,
    score: float,
    peso: float,
    fonte: str,
    disponivel: bool,
    descricao: str,
    metadata: dict[str, Any] | None = None,
) -> PredictionComponent:
    """
    Cria um componente com contribuição calculada.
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

    return PredictionComponent(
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
    *,
    machine_learning_probability: float | None,
) -> list[PredictionComponent]:
    """
    Monta os componentes auditáveis da previsão.
    """

    componentes = [
        _criar_componente(
            nome="opportunity",
            score=dados[
                "opportunity_score"
            ],
            peso=15.0,
            fonte="OPPORTUNITY_ENGINE",
            disponivel=True,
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
            peso=20.0,
            fonte="RISK_ENGINE",
            disponivel=True,
            descricao=(
                "Proteção obtida pelo inverso do "
                "Risk Score."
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
            peso=15.0,
            fonte="VOLATILITY_ENGINE",
            disponivel=True,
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
            peso=10.0,
            fonte="CONSENSUS_ENGINE",
            disponivel=True,
            descricao=(
                "Alinhamento das cotações entre "
                "as casas."
            ),
        ),
        _criar_componente(
            nome="trend",
            score=dados[
                "trend_score"
            ],
            peso=10.0,
            fonte="TREND_ENGINE",
            disponivel=True,
            descricao=(
                "Força do movimento recente "
                "das odds."
            ),
            metadata={
                "directional_score": (
                    dados[
                        "trend_directional_score"
                    ]
                ),
            },
        ),
        _criar_componente(
            nome="similarity",
            score=dados[
                "similarity_score"
            ],
            peso=15.0,
            fonte="SIMILARITY_ENGINE",
            disponivel=(
                dados[
                    "total_similar_cases"
                ]
                > 0
            ),
            descricao=(
                "Apoio de casos históricos "
                "semelhantes."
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
                "historical_survival_rate": (
                    dados[
                        "historical_survival_rate"
                    ]
                ),
            },
        ),
    ]

    componentes.append(
        _criar_componente(
            nome="machine_learning",
            score=(
                machine_learning_probability
                or 0.0
            ),
            peso=15.0,
            fonte="MACHINE_LEARNING",
            disponivel=(
                machine_learning_probability
                is not None
            ),
            descricao=(
                "Probabilidade gerada pelo modelo "
                "de Machine Learning ativo."
            ),
        )
    )

    return componentes


def _montar_metricas(
    dados: dict[str, Any],
    *,
    survival_probability: float,
    disappearance_probability: float,
    improvement_probability: float,
    expected_profit_percent: float,
    estimated_lifetime_minutes: float,
    confidence: str,
) -> PredictionMetrics:
    """
    Monta as métricas finais da previsão.
    """

    return PredictionMetrics(
        survival_probability=arredondar(
            survival_probability,
        ),
        disappearance_probability=arredondar(
            disappearance_probability,
        ),
        improvement_probability=arredondar(
            improvement_probability,
        ),
        expected_profit_percent=arredondar(
            expected_profit_percent,
            4,
        ),
        estimated_lifetime_minutes=arredondar(
            estimated_lifetime_minutes,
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
        ai_recommendation_score=arredondar(
            dados.get(
                "ai_recommendation_score",
                0.0,
            )
        ),
        decision_score=arredondar(
            dados.get(
                "decision_score",
                0.0,
            )
        ),
        total_similar_cases=normalizar_inteiro(
            dados["total_similar_cases"],
        ),
        survived_cases=normalizar_inteiro(
            dados["survived_cases"],
        ),
        disappeared_cases=normalizar_inteiro(
            dados["disappeared_cases"],
        ),
        average_survival_minutes=arredondar(
            dados.get(
                "historical_average_minutes",
                0.0,
            )
            or 0.0,
            4,
        ),
        average_profit_percent=arredondar(
            dados.get(
                "historical_average_profit",
                0.0,
            )
            or 0.0,
            4,
        ),
        confidence_level=confidence,
    )


def _obter_metadata(
    surebet: dict[str, Any],
    *,
    engines_available: int,
    machine_learning_available: bool,
    machine_learning_probability: float | None,
    machine_learning_confidence: float,
) -> dict[str, Any]:
    """
    Monta os metadados públicos do resultado.
    """

    return {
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
        "engines_available": engines_available,
        "total_engines": len(
            ENGINE_KEYS,
        ),
        "machine_learning_available": (
            machine_learning_available
        ),
        "machine_learning_probability": (
            arredondar(
                machine_learning_probability,
            )
            if machine_learning_probability
            is not None
            else None
        ),
        "machine_learning_confidence": (
            arredondar(
                machine_learning_confidence,
            )
        ),
    }

def _montar_surebet_para_ml(
    surebet: dict[str, Any],
    resultados: dict[str, dict[str, Any]],
    dados: dict[str, Any],
) -> dict[str, Any]:
    """
    Enriquece a surebet com os resultados disponíveis
    antes de enviá-la ao predictor oficial.
    """

    return {
        **surebet,
        "opportunity_engine": resultados.get(
            "opportunity_engine",
            {},
        ),
        "risk_engine": resultados.get(
            "risk_engine",
            {},
        ),
        "volatility_engine": resultados.get(
            "volatility_engine",
            {},
        ),
        "consensus_engine": resultados.get(
            "consensus_engine",
            {},
        ),
        "trend_engine": resultados.get(
            "trend_engine",
            {},
        ),
        "similarity_engine": resultados.get(
            "similarity_engine",
            {},
        ),
        "opportunity_score": dados.get(
            "opportunity_score",
            0.0,
        ),
        "opportunity_engine_score": dados.get(
            "opportunity_score",
            0.0,
        ),
        "risk_engine_score": dados.get(
            "risk_score",
            0.0,
        ),
        "volatility_engine_score": dados.get(
            "volatility_score",
            0.0,
        ),
        "consensus_engine_score": dados.get(
            "consensus_score",
            0.0,
        ),
        "trend_engine_score": dados.get(
            "trend_score",
            0.0,
        ),
        "trend_engine_directional_score": dados.get(
            "trend_directional_score",
            0.0,
        ),
        "similarity_engine_score": dados.get(
            "similarity_score",
            0.0,
        ),
        "survival_probability": (
            dados.get(
                "risk_survival_probability",
            )
            or 0.0
        ),
        "disappearance_probability": (
            dados.get(
                "risk_disappearance_probability",
            )
            or 0.0
        ),
    }


def analisar_previsao(
    surebet: dict[str, Any],
    *,
    forcar_recalculo: bool = False,
    similarity_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Executa o Prediction Engine completo.

    O motor combina:

    - Opportunity Engine;
    - Risk Engine;
    - Volatility Engine;
    - Consensus Engine;
    - Trend Engine;
    - Similarity Engine;
    - Machine Learning, quando disponível.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    resultados = _coletar_resultados_engines(
        surebet,
        forcar_recalculo=forcar_recalculo,
        similarity_kwargs=similarity_kwargs,
    )

    dados = _extrair_dados_engines(
        surebet,
        resultados,
    )

    surebet_para_ml = _montar_surebet_para_ml(
     surebet,
     resultados,
     dados,
    )

    previsao_ml = _obter_previsao_ml(
     surebet_para_ml,
    )

    machine_learning_probability = (
        _obter_probabilidade_ml(
            previsao_ml,
        )
    )

    machine_learning_confidence = (
        _obter_confianca_ml(
            previsao_ml,
        )
    )

    machine_learning_available = (
        machine_learning_probability
        is not None
    )

    survival_probability = (
        calcular_probabilidade_sobrevivencia(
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
            trend_directional_score=(
                dados[
                    "trend_directional_score"
                ]
            ),
            similarity_score=(
                dados["similarity_score"]
            ),
            historical_survival_rate=(
                dados[
                    "historical_survival_rate"
                ]
            ),
            machine_learning_probability=(
                machine_learning_probability
            ),
        )
    )

    disappearance_probability = (
        calcular_probabilidade_desaparecimento(
            survival_probability,
            risk_score=(
                dados["risk_score"]
            ),
            volatility_score=(
                dados["volatility_score"]
            ),
        )
    )

    improvement_probability = (
        calcular_probabilidade_melhoria(
            trend_directional_score=(
                dados[
                    "trend_directional_score"
                ]
            ),
            trend_score=(
                dados["trend_score"]
            ),
            volatility_score=(
                dados["volatility_score"]
            ),
            risk_score=(
                dados["risk_score"]
            ),
            consensus_score=(
                dados["consensus_score"]
            ),
            opportunity_score=(
                dados["opportunity_score"]
            ),
        )
    )

    estimated_lifetime_minutes = (
        estimar_tempo_vida_minutos(
            survival_probability=(
                survival_probability
            ),
            risk_score=(
                dados["risk_score"]
            ),
            volatility_score=(
                dados["volatility_score"]
            ),
            historical_average_minutes=(
                dados[
                    "historical_average_minutes"
                ]
            ),
            total_similar_cases=(
                dados["total_similar_cases"]
            ),
        )
    )

    expected_profit_percent = (
        estimar_lucro_esperado(
            current_profit_percent=(
                dados[
                    "current_profit_percent"
                ]
            ),
            improvement_probability=(
                improvement_probability
            ),
            trend_directional_score=(
                dados[
                    "trend_directional_score"
                ]
            ),
            risk_score=(
                dados["risk_score"]
            ),
            historical_average_profit=(
                dados[
                    "historical_average_profit"
                ]
            ),
            total_similar_cases=(
                dados["total_similar_cases"]
            ),
        )
    )

    prediction_score = (
        calcular_prediction_score(
            survival_probability=(
                survival_probability
            ),
            disappearance_probability=(
                disappearance_probability
            ),
            improvement_probability=(
                improvement_probability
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
            similarity_score=(
                dados["similarity_score"]
            ),
        )
    )

    classification = classificar_previsao(
        prediction_score,
    )

    confidence = calcular_confianca(
        engines_available=(
            dados["engines_available"]
        ),
        total_engines=len(
            ENGINE_KEYS,
        ),
        total_similar_cases=(
            dados["total_similar_cases"]
        ),
        labeled_cases=(
            dados["labeled_cases"]
        ),
        machine_learning_available=(
            machine_learning_available
        ),
        machine_learning_confidence=(
            machine_learning_confidence
        ),
    )

    status = obter_status_previsao(
        engines_available=(
            dados["engines_available"]
        ),
        survival_probability=(
            survival_probability
        ),
    )

    positive_factors = gerar_fatores_positivos(
        survival_probability=(
            survival_probability
        ),
        disappearance_probability=(
            disappearance_probability
        ),
        improvement_probability=(
            improvement_probability
        ),
        expected_profit_percent=(
            expected_profit_percent
        ),
        estimated_lifetime_minutes=(
            estimated_lifetime_minutes
        ),
        consensus_score=(
            dados["consensus_score"]
        ),
        similarity_score=(
            dados["similarity_score"]
        ),
        total_similar_cases=(
            dados["total_similar_cases"]
        ),
    )

    attention_factors = gerar_fatores_atencao(
        survival_probability=(
            survival_probability
        ),
        disappearance_probability=(
            disappearance_probability
        ),
        improvement_probability=(
            improvement_probability
        ),
        expected_profit_percent=(
            expected_profit_percent
        ),
        estimated_lifetime_minutes=(
            estimated_lifetime_minutes
        ),
        risk_score=(
            dados["risk_score"]
        ),
        volatility_score=(
            dados["volatility_score"]
        ),
        total_similar_cases=(
            dados["total_similar_cases"]
        ),
        labeled_cases=(
            dados["labeled_cases"]
        ),
    )

    metrics = _montar_metricas(
        dados,
        survival_probability=(
            survival_probability
        ),
        disappearance_probability=(
            disappearance_probability
        ),
        improvement_probability=(
            improvement_probability
        ),
        expected_profit_percent=(
            expected_profit_percent
        ),
        estimated_lifetime_minutes=(
            estimated_lifetime_minutes
        ),
        confidence=confidence,
    )

    components = _montar_componentes(
        dados,
        machine_learning_probability=(
            machine_learning_probability
        ),
    )

    resultado = PredictionResult(
        engine="PREDICTION_ENGINE",
        engine_version=(
            PREDICTION_ENGINE_VERSION
        ),
        status=status,
        score=arredondar(
            prediction_score,
        ),
        classification=classification,
        confidence=confidence,
        summary=gerar_resumo_previsao(
            survival_probability=(
                survival_probability
            ),
            disappearance_probability=(
                disappearance_probability
            ),
            improvement_probability=(
                improvement_probability
            ),
        ),
        metrics=metrics,
        components=components,
        positive_factors=(
            positive_factors
        ),
        attention_factors=(
            attention_factors
        ),
        metadata=_obter_metadata(
            surebet,
            engines_available=(
                dados["engines_available"]
            ),
            machine_learning_available=(
                machine_learning_available
            ),
            machine_learning_probability=(
                machine_learning_probability
            ),
            machine_learning_confidence=(
                machine_learning_confidence
            ),
        ),
    )

    resposta = resultado.to_dict()

    resposta["engine_results"] = {
        chave: {
            "status": _obter_status_engine(
                valor,
            ),
            "score": arredondar(
                valor.get(
                    "score",
                    0.0,
                )
            ),
            "classification": valor.get(
                "classification",
            ),
            "confidence": valor.get(
                "confidence",
            ),
        }
        for chave, valor in resultados.items()
    }

    resposta["machine_learning_prediction"] = (
       previsao_ml
    )
    
    return resposta


def analisar_previsao_segura(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa a previsão sem interromper o scanner
    caso ocorra uma falha inesperada.
    """

    try:
        return analisar_previsao(
            surebet,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do "
            "Prediction Engine.",
        )

        resultado = PredictionResult(
            engine="PREDICTION_ENGINE",
            engine_version=(
                PREDICTION_ENGINE_VERSION
            ),
            status=STATUS_ERRO,
            score=0.0,
            classification="MUITO_BAIXA",
            confidence="MUITO_BAIXA",
            summary=(
                "Não foi possível concluir a "
                "previsão da oportunidade."
            ),
            metrics=PredictionMetrics(),
            components=[],
            positive_factors=[],
            attention_factors=[
                "O Prediction Engine encontrou "
                "um erro durante a análise."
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


def executar_prediction_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Nome público para uso pelo futuro Orchestrator.
    """

    return analisar_previsao(
        surebet,
        **kwargs,
    )


def executar_prediction_engine_seguro(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Versão segura para integrações.
    """

    return analisar_previsao_segura(
        surebet,
        **kwargs,
    )


def obter_prediction_score(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> float:
    """
    Retorna somente o Prediction Score.
    """

    resultado = analisar_previsao(
        surebet,
        **kwargs,
    )

    return normalizar_numero(
        resultado.get(
            "score",
        )
    )


def enriquecer_com_prediction_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Adiciona o resultado da previsão sem remover
    os campos existentes.
    """

    resultado = analisar_previsao_segura(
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
        "prediction_engine": resultado,
        "prediction_engine_score": (
            resultado.get(
                "score",
                0.0,
            )
        ),
        "prediction_engine_classification": (
            resultado.get(
                "classification",
                "MUITO_BAIXA",
            )
        ),
        "prediction_engine_confidence": (
            resultado.get(
                "confidence",
                "MUITO_BAIXA",
            )
        ),
        "survival_probability": (
            metrics.get(
                "survival_probability",
                0.0,
            )
        ),
        "disappearance_probability": (
            metrics.get(
                "disappearance_probability",
                0.0,
            )
        ),
        "improvement_probability": (
            metrics.get(
                "improvement_probability",
                0.0,
            )
        ),
        "estimated_lifetime_minutes": (
            metrics.get(
                "estimated_lifetime_minutes",
                0.0,
            )
        ),
        "expected_profit_percent": (
            metrics.get(
                "expected_profit_percent",
                0.0,
            )
        ),
    }