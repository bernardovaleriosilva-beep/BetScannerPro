from __future__ import annotations

import math
from typing import Any


PREDICTION_RULES_VERSION = "2.0.0"

CLASSIFICACAO_MUITO_ALTA = "MUITO_ALTA"
CLASSIFICACAO_ALTA = "ALTA"
CLASSIFICACAO_MODERADA = "MODERADA"
CLASSIFICACAO_BAIXA = "BAIXA"
CLASSIFICACAO_MUITO_BAIXA = "MUITO_BAIXA"


def normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float finito.
    """

    try:
        numero = float(
            valor,
        )

        if not math.isfinite(
            numero,
        ):
            return padrao

        return numero

    except (
        TypeError,
        ValueError,
    ):
        return padrao


def normalizar_inteiro(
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


def limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um número dentro do intervalo informado.
    """

    numero = normalizar_numero(
        valor,
    )

    return max(
        minimo,
        min(
            maximo,
            numero,
        ),
    )


def arredondar(
    valor: Any,
    casas: int = 2,
) -> float:
    """
    Normaliza e arredonda um valor.
    """

    return round(
        normalizar_numero(
            valor,
        ),
        casas,
    )


def calcular_score_protecao(
    *,
    opportunity_score: float,
    risk_score: float,
    volatility_score: float,
    consensus_score: float,
    similarity_score: float,
) -> float:
    """
    Calcula um índice geral de proteção.

    Quanto maior o resultado, melhores os sinais
    favoráveis à permanência da oportunidade.
    """

    opportunity = limitar(
        opportunity_score,
    )

    risk_protection = 100 - limitar(
        risk_score,
    )

    volatility_protection = 100 - limitar(
        volatility_score,
    )

    consensus = limitar(
        consensus_score,
    )

    similarity = limitar(
        similarity_score,
    )

    return limitar(
        opportunity * 0.25
        + risk_protection * 0.25
        + volatility_protection * 0.20
        + consensus * 0.15
        + similarity * 0.15,
    )


def calcular_probabilidade_sobrevivencia(
    *,
    opportunity_score: float = 0.0,
    risk_score: float = 0.0,
    volatility_score: float = 0.0,
    consensus_score: float = 0.0,
    trend_score: float = 0.0,
    trend_directional_score: float = 0.0,
    similarity_score: float = 0.0,
    historical_survival_rate: float | None = None,
    machine_learning_probability: float | None = None,
) -> float:
    """
    Estima a probabilidade de sobrevivência.

    Combina regras heurísticas, apoio histórico e,
    quando disponível, probabilidade do modelo de ML.
    """

    opportunity = limitar(
        opportunity_score,
    )

    risk_protection = 100 - limitar(
        risk_score,
    )

    volatility_protection = 100 - limitar(
        volatility_score,
    )

    consensus = limitar(
        consensus_score,
    )

    similarity = limitar(
        similarity_score,
    )

    trend_strength = limitar(
        trend_score,
    )

    directional = limitar(
        (
            normalizar_numero(
                trend_directional_score,
            )
            + 100
        )
        / 2,
    )

    componentes = [
        (
            opportunity,
            0.20,
        ),
        (
            risk_protection,
            0.25,
        ),
        (
            volatility_protection,
            0.18,
        ),
        (
            consensus,
            0.12,
        ),
        (
            similarity,
            0.10,
        ),
        (
            trend_strength,
            0.05,
        ),
        (
            directional,
            0.05,
        ),
    ]

    if historical_survival_rate is not None:
        componentes.append(
            (
                limitar(
                    historical_survival_rate,
                ),
                0.15,
            )
        )

    if machine_learning_probability is not None:
        componentes.append(
            (
                limitar(
                    machine_learning_probability,
                ),
                0.25,
            )
        )

    soma_pesos = sum(
        peso
        for _, peso in componentes
    )

    if soma_pesos <= 0:
        return 0.0

    resultado = sum(
        valor * peso
        for valor, peso in componentes
    ) / soma_pesos

    return limitar(
        resultado,
    )


def calcular_probabilidade_desaparecimento(
    survival_probability: float,
    *,
    risk_score: float = 0.0,
    volatility_score: float = 0.0,
) -> float:
    """
    Estima a probabilidade de desaparecimento.

    A base é o complemento da sobrevivência, com
    pequeno ajuste de risco e volatilidade.
    """

    sobrevivencia = limitar(
        survival_probability,
    )

    risco = limitar(
        risk_score,
    )

    volatilidade = limitar(
        volatility_score,
    )

    complemento = 100 - sobrevivencia

    ajuste = (
        risco * 0.10
        + volatilidade * 0.08
    )

    return limitar(
        complemento * 0.82
        + ajuste,
    )


def calcular_probabilidade_melhoria(
    *,
    trend_directional_score: float = 0.0,
    trend_score: float = 0.0,
    volatility_score: float = 0.0,
    risk_score: float = 0.0,
    consensus_score: float = 0.0,
    opportunity_score: float = 0.0,
) -> float:
    """
    Estima a chance de melhora da oportunidade.

    Tendência positiva favorece melhoria. Risco e
    volatilidade reduzem a confiança nessa melhora.
    """

    directional = normalizar_numero(
        trend_directional_score,
    )

    tendencia_positiva = limitar(
        max(
            0.0,
            directional,
        ),
    )

    trend_strength = limitar(
        trend_score,
    )

    stability = 100 - limitar(
        volatility_score,
    )

    safety = 100 - limitar(
        risk_score,
    )

    consensus = limitar(
        consensus_score,
    )

    opportunity = limitar(
        opportunity_score,
    )

    score = (
        tendencia_positiva * 0.35
        + trend_strength * 0.20
        + stability * 0.15
        + safety * 0.10
        + consensus * 0.10
        + opportunity * 0.10
    )

    if directional <= 0:
        score *= 0.45

    return limitar(
        score,
    )


def estimar_tempo_vida_minutos(
    *,
    survival_probability: float = 0.0,
    risk_score: float = 0.0,
    volatility_score: float = 0.0,
    historical_average_minutes: float | None = None,
    total_similar_cases: int = 0,
) -> float:
    """
    Estima o tempo de vida da oportunidade.

    O resultado é limitado a 120 minutos para evitar
    estimativas excessivas.
    """

    sobrevivencia = limitar(
        survival_probability,
    )

    risk_protection = 100 - limitar(
        risk_score,
    )

    volatility_protection = 100 - limitar(
        volatility_score,
    )

    estimativa_heuristica = (
        sobrevivencia * 0.35
        + risk_protection * 0.20
        + volatility_protection * 0.15
    )

    estimativa_heuristica = (
        estimativa_heuristica
        / 100
        * 30
    )

    if (
        historical_average_minutes is not None
        and normalizar_numero(
            historical_average_minutes,
        )
        > 0
    ):
        media_historica = limitar(
            historical_average_minutes,
            0.0,
            120.0,
        )

        volume = normalizar_inteiro(
            total_similar_cases,
        )

        peso_historico = limitar(
            volume / 20,
            0.10,
            0.70,
        )

        estimativa = (
            estimativa_heuristica
            * (
                1 - peso_historico
            )
            + media_historica
            * peso_historico
        )

    else:
        estimativa = estimativa_heuristica

    return limitar(
        estimativa,
        0.0,
        120.0,
    )


def estimar_lucro_esperado(
    *,
    current_profit_percent: float = 0.0,
    improvement_probability: float = 0.0,
    trend_directional_score: float = 0.0,
    risk_score: float = 0.0,
    historical_average_profit: float | None = None,
    total_similar_cases: int = 0,
) -> float:
    """
    Estima o lucro percentual futuro.

    O resultado representa uma expectativa heurística,
    não uma garantia financeira.
    """

    lucro_atual = normalizar_numero(
        current_profit_percent,
    )

    improvement = limitar(
        improvement_probability,
    ) / 100

    directional = normalizar_numero(
        trend_directional_score,
    ) / 100

    risco = limitar(
        risk_score,
    ) / 100

    ajuste_tendencia = (
        lucro_atual
        * directional
        * 0.20
    )

    ajuste_melhoria = (
        lucro_atual
        * improvement
        * 0.25
    )

    penalidade_risco = (
        lucro_atual
        * risco
        * 0.18
    )

    estimativa = (
        lucro_atual
        + ajuste_tendencia
        + ajuste_melhoria
        - penalidade_risco
    )

    if (
        historical_average_profit is not None
        and normalizar_numero(
            historical_average_profit,
        )
        != 0
    ):
        lucro_historico = normalizar_numero(
            historical_average_profit,
        )

        volume = normalizar_inteiro(
            total_similar_cases,
        )

        peso_historico = limitar(
            volume / 20,
            0.05,
            0.50,
        )

        estimativa = (
            estimativa
            * (
                1 - peso_historico
            )
            + lucro_historico
            * peso_historico
        )

    return limitar(
        estimativa,
        -100.0,
        100.0,
    )


def calcular_prediction_score(
    *,
    survival_probability: float,
    disappearance_probability: float,
    improvement_probability: float,
    opportunity_score: float,
    risk_score: float,
    volatility_score: float,
    consensus_score: float,
    similarity_score: float,
) -> float:
    """
    Calcula o score final da previsão.
    """

    sobrevivencia = limitar(
        survival_probability,
    )

    desaparecimento_protegido = (
        100 - limitar(
            disappearance_probability,
        )
    )

    improvement = limitar(
        improvement_probability,
    )

    opportunity = limitar(
        opportunity_score,
    )

    risk_protection = 100 - limitar(
        risk_score,
    )

    volatility_protection = 100 - limitar(
        volatility_score,
    )

    consensus = limitar(
        consensus_score,
    )

    similarity = limitar(
        similarity_score,
    )

    return limitar(
        sobrevivencia * 0.30
        + desaparecimento_protegido * 0.15
        + improvement * 0.10
        + opportunity * 0.15
        + risk_protection * 0.10
        + volatility_protection * 0.08
        + consensus * 0.05
        + similarity * 0.07,
    )


def classificar_previsao(
    score: float,
) -> str:
    """
    Classifica o score final da previsão.
    """

    valor = limitar(
        score,
    )

    if valor >= 90:
        return CLASSIFICACAO_MUITO_ALTA

    if valor >= 75:
        return CLASSIFICACAO_ALTA

    if valor >= 55:
        return CLASSIFICACAO_MODERADA

    if valor >= 35:
        return CLASSIFICACAO_BAIXA

    return CLASSIFICACAO_MUITO_BAIXA


def calcular_confianca(
    *,
    engines_available: int,
    total_engines: int = 6,
    total_similar_cases: int = 0,
    labeled_cases: int = 0,
    machine_learning_available: bool = False,
    machine_learning_confidence: float = 0.0,
) -> str:
    """
    Calcula a confiança da previsão com base na
    cobertura dos dados disponíveis.
    """

    disponiveis = normalizar_inteiro(
        engines_available,
    )

    total = max(
        1,
        normalizar_inteiro(
            total_engines,
            6,
        ),
    )

    cobertura = limitar(
        (
            disponiveis
            / total
        )
        * 100,
    )

    volume = limitar(
        normalizar_inteiro(
            total_similar_cases,
        )
        / 20
        * 100,
    )

    rotulagem = limitar(
        (
            normalizar_inteiro(
                labeled_cases,
            )
            / max(
                1,
                normalizar_inteiro(
                    total_similar_cases,
                ),
            )
        )
        * 100,
    )

    score = (
        cobertura * 0.55
        + volume * 0.20
        + rotulagem * 0.15
    )

    if machine_learning_available:
        score += (
            limitar(
                machine_learning_confidence,
            )
            * 0.10
        )

    if score >= 85:
        return "MUITO_ALTA"

    if score >= 65:
        return "ALTA"

    if score >= 45:
        return "MEDIA"

    if score >= 25:
        return "BAIXA"

    return "MUITO_BAIXA"


def gerar_fatores_positivos(
    *,
    survival_probability: float,
    disappearance_probability: float,
    improvement_probability: float,
    expected_profit_percent: float,
    estimated_lifetime_minutes: float,
    consensus_score: float,
    similarity_score: float,
    total_similar_cases: int,
) -> list[str]:
    """
    Gera fatores positivos da previsão.
    """

    fatores: list[str] = []

    if survival_probability >= 80:
        fatores.append(
            "A probabilidade estimada de sobrevivência "
            "é elevada."
        )
    elif survival_probability >= 65:
        fatores.append(
            "A probabilidade estimada de sobrevivência "
            "é favorável."
        )

    if disappearance_probability <= 15:
        fatores.append(
            "A probabilidade estimada de "
            "desaparecimento é baixa."
        )

    if improvement_probability >= 65:
        fatores.append(
            "Existe boa probabilidade de melhora "
            "da oportunidade."
        )

    if expected_profit_percent > 0:
        fatores.append(
            "O lucro esperado permanece positivo."
        )

    if estimated_lifetime_minutes >= 10:
        fatores.append(
            "A oportunidade possui boa estimativa "
            "de tempo de vida."
        )

    if consensus_score >= 80:
        fatores.append(
            "As casas apresentam bom consenso."
        )

    if similarity_score >= 80:
        fatores.append(
            "O histórico apresenta casos muito "
            "semelhantes."
        )

    if total_similar_cases >= 10:
        fatores.append(
            "A previsão possui bom volume de casos "
            "históricos."
        )

    return fatores


def gerar_fatores_atencao(
    *,
    survival_probability: float,
    disappearance_probability: float,
    improvement_probability: float,
    expected_profit_percent: float,
    estimated_lifetime_minutes: float,
    risk_score: float,
    volatility_score: float,
    total_similar_cases: int,
    labeled_cases: int,
) -> list[str]:
    """
    Gera fatores que exigem atenção.
    """

    fatores: list[str] = []

    if survival_probability < 50:
        fatores.append(
            "A probabilidade estimada de sobrevivência "
            "está baixa."
        )

    if disappearance_probability >= 50:
        fatores.append(
            "A probabilidade estimada de "
            "desaparecimento está elevada."
        )

    if improvement_probability < 30:
        fatores.append(
            "A chance estimada de melhora é limitada."
        )

    if expected_profit_percent <= 0:
        fatores.append(
            "O lucro esperado não é positivo."
        )

    if estimated_lifetime_minutes < 3:
        fatores.append(
            "O tempo de vida estimado é reduzido."
        )

    if risk_score >= 60:
        fatores.append(
            "O Risk Engine indica risco elevado."
        )

    if volatility_score >= 60:
        fatores.append(
            "O Volatility Engine indica mudanças "
            "rápidas nas odds."
        )

    if total_similar_cases < 5:
        fatores.append(
            "A quantidade de casos históricos "
            "semelhantes ainda é pequena."
        )

    if labeled_cases < 5:
        fatores.append(
            "A quantidade de casos históricos "
            "rotulados ainda é limitada."
        )

    return fatores


def gerar_resumo_previsao(
    *,
    survival_probability: float,
    disappearance_probability: float,
    improvement_probability: float,
) -> str:
    """
    Gera um resumo legível da previsão.
    """

    if (
        survival_probability >= 80
        and disappearance_probability <= 20
    ):
        return (
            "A oportunidade apresenta alta "
            "probabilidade estimada de permanência."
        )

    if (
        survival_probability >= 60
        and disappearance_probability < 40
    ):
        return (
            "A oportunidade apresenta cenário "
            "preditivo favorável."
        )

    if improvement_probability >= 65:
        return (
            "A oportunidade apresenta possibilidade "
            "relevante de melhora, mas deve ser "
            "monitorada."
        )

    if disappearance_probability >= 60:
        return (
            "A oportunidade apresenta alta chance "
            "estimada de desaparecer rapidamente."
        )

    return (
        "A previsão apresenta sinais mistos e exige "
        "análise conjunta dos demais motores."
    )


def obter_status_previsao(
    *,
    engines_available: int,
    survival_probability: float,
) -> str:
    """
    Define o status público da previsão.
    """

    if engines_available <= 0:
        return "DADOS_INSUFICIENTES"

    if survival_probability <= 0:
        return "DADOS_INSUFICIENTES"

    return "OK"