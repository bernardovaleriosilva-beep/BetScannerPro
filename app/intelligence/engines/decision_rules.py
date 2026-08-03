from __future__ import annotations

import math
from typing import Any


DECISION_RULES_VERSION = "2.0.0"


def normalizar_numero(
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


def limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Limita um valor dentro do intervalo informado.
    """

    numero = normalizar_numero(valor)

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
    Arredondamento numérico padronizado.
    """

    return round(
        normalizar_numero(valor),
        casas,
    )


def calcular_decision_score(
    *,
    prediction_score: float,
    opportunity_score: float,
    risk_score: float,
    volatility_score: float,
    consensus_score: float,
    trend_score: float,
    similarity_score: float,
) -> float:
    """
    Calcula o score consolidado da decisão.

    Resultado:
        0   = decisão muito desfavorável
        100 = decisão extremamente favorável
    """

    prediction = limitar(
        prediction_score,
    )

    opportunity = limitar(
        opportunity_score,
    )

    risk_protection = (
        100
        - limitar(
            risk_score,
        )
    )

    volatility_protection = (
        100
        - limitar(
            volatility_score,
        )
    )

    consensus = limitar(
        consensus_score,
    )

    trend = limitar(
        trend_score,
    )

    similarity = limitar(
        similarity_score,
    )

    score = (
        prediction * 0.35
        + opportunity * 0.20
        + risk_protection * 0.15
        + volatility_protection * 0.10
        + consensus * 0.08
        + trend * 0.05
        + similarity * 0.07
    )

    return limitar(
        score,
    )


def classificar_decisao(
    score: float,
) -> str:
    """
    Classifica a qualidade da decisão.
    """

    valor = limitar(
        score,
    )

    if valor >= 90:
        return "EXCELENTE"

    if valor >= 80:
        return "MUITO_ALTA"

    if valor >= 65:
        return "ALTA"

    if valor >= 50:
        return "MODERADA"

    if valor >= 35:
        return "BAIXA"

    return "MUITO_BAIXA"


def decidir_acao(
    *,
    prediction_score: float,
    survival_probability: float,
    expected_profit_percent: float,
    risk_score: float,
    volatility_score: float,
) -> str:
    """
    Define a ação operacional principal.
    """

    prediction = limitar(
        prediction_score,
    )

    survival = limitar(
        survival_probability,
    )

    profit = normalizar_numero(
        expected_profit_percent,
    )

    risk = limitar(
        risk_score,
    )

    volatility = limitar(
        volatility_score,
    )

    if (
        prediction >= 85
        and survival >= 80
        and risk <= 25
        and volatility <= 25
        and profit >= 4
    ):
        return "ENTRAR_AGORA"

    if (
        prediction >= 70
        and survival >= 70
        and risk <= 45
        and profit > 0
    ):
        return "OBSERVAR"

    if (
        prediction >= 50
        and survival >= 45
    ):
        return "AGUARDAR"

    return "DESCARTAR"


def calcular_prioridade(
    decision_score: float,
) -> str:
    """
    Define a prioridade operacional.
    """

    score = limitar(
        decision_score,
    )

    if score >= 90:
        return "CRITICA"

    if score >= 80:
        return "URGENTE"

    if score >= 65:
        return "ALTA"

    if score >= 50:
        return "NORMAL"

    return "BAIXA"


def calcular_urgencia(
    *,
    estimated_lifetime_minutes: float,
    survival_probability: float,
) -> float:
    """
    Calcula o score de urgência entre 0 e 100.
    """

    lifetime = max(
        0.0,
        normalizar_numero(
            estimated_lifetime_minutes,
        ),
    )

    survival = limitar(
        survival_probability,
    )

    if lifetime <= 5:
        urgency_time = 45.0

    elif lifetime <= 10:
        urgency_time = 35.0

    elif lifetime <= 20:
        urgency_time = 20.0

    else:
        urgency_time = 10.0

    urgency = (
        urgency_time
        + survival * 0.40
    )

    return limitar(
        urgency,
    )


def recomendar_percentual_banca(
    *,
    decision_score: float,
    risk_score: float,
) -> float:
    """
    Sugere um percentual conservador da banca.

    O resultado é limitado a 10%.
    """

    decision = limitar(
        decision_score,
    )

    risk = limitar(
        risk_score,
    )

    protection = (
        100
        - risk
    ) / 100

    stake = (
        decision
        / 10
    ) * protection

    return arredondar(
        limitar(
            stake,
            0.0,
            10.0,
        ),
        2,
    )

def calcular_confianca_decisao(
    *,
    prediction_confidence: str,
    engines_available: int,
    total_engines: int = 6,
    total_similar_cases: int = 0,
    labeled_cases: int = 0,
    machine_learning_available: bool = False,
) -> str:
    """
    Calcula o nível de confiança da decisão.
    """

    mapa_confianca = {
        "MUITO_BAIXA": 15.0,
        "BAIXA": 35.0,
        "MEDIA": 55.0,
        "MÉDIA": 55.0,
        "ALTA": 75.0,
        "MUITO_ALTA": 95.0,
    }

    prediction_score = mapa_confianca.get(
        str(
            prediction_confidence or "",
        )
        .strip()
        .upper(),
        0.0,
    )

    disponiveis = max(
        0,
        int(
            normalizar_numero(
                engines_available,
            )
        ),
    )

    total = max(
        1,
        int(
            normalizar_numero(
                total_engines,
                6,
            )
        ),
    )

    cobertura = limitar(
        (
            disponiveis
            / total
        )
        * 100,
    )

    volume_historico = limitar(
        (
            max(
                0,
                int(
                    normalizar_numero(
                        total_similar_cases,
                    )
                ),
            )
            / 20
        )
        * 100,
    )

    qualidade_rotulos = 0.0

    if total_similar_cases > 0:
        qualidade_rotulos = limitar(
            (
                max(
                    0,
                    int(
                        normalizar_numero(
                            labeled_cases,
                        )
                    ),
                )
                / max(
                    1,
                    int(
                        normalizar_numero(
                            total_similar_cases,
                        )
                    ),
                )
            )
            * 100,
        )

    score = (
        prediction_score * 0.45
        + cobertura * 0.35
        + volume_historico * 0.10
        + qualidade_rotulos * 0.10
    )

    if machine_learning_available:
        score = limitar(
            score + 5,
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


def gerar_fatores_positivos_decisao(
    *,
    prediction_score: float,
    survival_probability: float,
    expected_profit_percent: float,
    estimated_lifetime_minutes: float,
    opportunity_score: float,
    risk_score: float,
    volatility_score: float,
    consensus_score: float,
    trend_score: float,
    similarity_score: float,
) -> list[str]:
    """
    Gera fatores favoráveis à decisão.
    """

    fatores: list[str] = []

    if prediction_score >= 85:
        fatores.append(
            "O Prediction Engine apresenta score muito elevado."
        )
    elif prediction_score >= 70:
        fatores.append(
            "O Prediction Engine apresenta cenário favorável."
        )

    if survival_probability >= 80:
        fatores.append(
            "A probabilidade estimada de sobrevivência é alta."
        )
    elif survival_probability >= 65:
        fatores.append(
            "A probabilidade estimada de sobrevivência é positiva."
        )

    if expected_profit_percent >= 5:
        fatores.append(
            "O lucro esperado está em faixa atrativa."
        )
    elif expected_profit_percent > 0:
        fatores.append(
            "O lucro esperado permanece positivo."
        )

    if estimated_lifetime_minutes >= 10:
        fatores.append(
            "A oportunidade possui tempo estimado suficiente para análise."
        )

    if opportunity_score >= 80:
        fatores.append(
            "A qualidade financeira da oportunidade é elevada."
        )
    elif opportunity_score >= 65:
        fatores.append(
            "A qualidade financeira da oportunidade é favorável."
        )

    if risk_score <= 20:
        fatores.append(
            "O risco estimado está baixo."
        )

    if volatility_score <= 20:
        fatores.append(
            "As odds apresentam boa estabilidade."
        )

    if consensus_score >= 80:
        fatores.append(
            "As casas apresentam forte consenso."
        )

    if trend_score >= 60:
        fatores.append(
            "A tendência apresenta força relevante."
        )

    if similarity_score >= 80:
        fatores.append(
            "O histórico contém casos muito semelhantes."
        )

    return fatores


def gerar_fatores_atencao_decisao(
    *,
    prediction_score: float,
    survival_probability: float,
    disappearance_probability: float,
    expected_profit_percent: float,
    estimated_lifetime_minutes: float,
    risk_score: float,
    volatility_score: float,
    similarity_score: float,
    total_similar_cases: int,
    labeled_cases: int,
) -> list[str]:
    """
    Gera fatores que recomendam cautela.
    """

    fatores: list[str] = []

    if prediction_score < 50:
        fatores.append(
            "O Prediction Score está baixo."
        )

    if survival_probability < 50:
        fatores.append(
            "A probabilidade estimada de sobrevivência está baixa."
        )

    if disappearance_probability >= 50:
        fatores.append(
            "A probabilidade de desaparecimento está elevada."
        )

    if expected_profit_percent <= 0:
        fatores.append(
            "O lucro esperado não é positivo."
        )
    elif expected_profit_percent < 2:
        fatores.append(
            "O lucro esperado está muito reduzido."
        )

    if estimated_lifetime_minutes < 3:
        fatores.append(
            "A oportunidade pode permanecer disponível por pouco tempo."
        )

    if risk_score >= 60:
        fatores.append(
            "O Risk Engine indica risco alto."
        )
    elif risk_score >= 40:
        fatores.append(
            "O Risk Engine indica risco moderado."
        )

    if volatility_score >= 60:
        fatores.append(
            "As odds apresentam volatilidade elevada."
        )
    elif volatility_score >= 40:
        fatores.append(
            "As odds apresentam volatilidade moderada."
        )

    if similarity_score < 50:
        fatores.append(
            "O apoio histórico por similaridade é limitado."
        )

    if total_similar_cases < 5:
        fatores.append(
            "A quantidade de casos históricos semelhantes ainda é pequena."
        )

    if labeled_cases < 5:
        fatores.append(
            "A quantidade de casos históricos rotulados ainda é limitada."
        )

    return fatores


def gerar_resumo_decisao(
    *,
    decision: str,
    decision_score: float,
    expected_profit_percent: float,
    survival_probability: float,
) -> str:
    """
    Gera um resumo operacional da decisão.
    """

    acao = str(
        decision or "",
    ).strip().upper()

    if acao == "ENTRAR_AGORA":
        return (
            "A oportunidade apresenta indicadores fortes para entrada imediata, "
            f"com score de decisão de {decision_score:.2f}, "
            f"sobrevivência estimada em {survival_probability:.2f}% "
            f"e lucro esperado de {expected_profit_percent:.2f}%."
        )

    if acao == "OBSERVAR":
        return (
            "A oportunidade é favorável, mas ainda deve ser observada antes da entrada. "
            f"O score de decisão atual é {decision_score:.2f}."
        )

    if acao == "AGUARDAR":
        return (
            "Os sinais ainda não são suficientes para uma entrada segura. "
            "Recomenda-se aguardar novas atualizações."
        )

    return (
        "A oportunidade apresenta indicadores desfavoráveis "
        "e deve ser descartada nas condições atuais."
    )


def obter_status_decisao(
    *,
    prediction_status: str,
    decision_score: float,
) -> str:
    """
    Define o status público do Decision Engine.
    """

    status = str(
        prediction_status or "",
    ).strip().upper()

    if status == "ERRO":
        return "ERRO"

    if status in {
        "",
        "DADOS_INSUFICIENTES",
    }:
        return "DADOS_INSUFICIENTES"

    if decision_score <= 0:
        return "DADOS_INSUFICIENTES"

    return "OK"