from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Iterable


FEATURE_VECTOR_VERSION = "2.0.0"

CATEGORIA_DESCONHECIDA = "SEM_DADOS"

FEATURE_NAMES: tuple[str, ...] = (
    "lucro_percentual",
    "roi_percentual",
    "margem_percentual",
    "soma_probabilidades",
    "investimento_total",
    "retorno_garantido",
    "lucro_estimado",
    "survival_probability",
    "disappearance_probability",
    "improvement_probability",
    "estimated_lifetime_minutes",
    "opportunity_engine_score",
    "risk_engine_score",
    "volatility_engine_score",
    "consensus_engine_score",
    "trend_engine_score",
    "trend_directional_score",
    "ai_recommendation_score",
    "decision_score",
    "prediction_score",
    "quantidade_casas",
    "quantidade_apostas",
    "quantidade_mudancas",
    "odds_em_alerta",
    "tendencias_subindo",
    "tendencias_caindo",
    "tendencias_estaveis",
    "tendencias_indefinidas",
    "confianca_media_previsoes",
    "consenso_direcional",
    "amplitude_media_percentual",
    "coeficiente_variacao_medio",
    "maior_variacao_percentual",
    "odd_media",
    "odd_minima",
    "odd_maxima",
    "dispersao_odds",
    "proporcao_tendencias_subindo",
    "proporcao_tendencias_caindo",
    "proporcao_alertas",
    "proporcao_casas_por_aposta",
    "ativa",
)


@dataclass(slots=True)
class FeatureVector:
    """
    Representa uma surebet convertida em vetor
    numérico estável e normalizado.
    """

    version: str
    feature_names: list[str]
    raw_features: dict[str, float]
    normalized_features: dict[str, float]
    vector: list[float]
    metadata: dict[str, Any]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o vetor para formato serializável.
        """

        return asdict(
            self,
        )


def _normalizar_numero(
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


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte diferentes representações em booleano.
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
        texto = valor.strip().lower()

        return texto in {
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


def _normalizar_texto(
    valor: Any,
    padrao: str = CATEGORIA_DESCONHECIDA,
) -> str:
    """
    Normaliza valores textuais.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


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


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 1.0,
) -> float:
    """
    Mantém um número dentro do intervalo definido.
    """

    return max(
        minimo,
        min(
            maximo,
            valor,
        ),
    )


def _dividir_seguro(
    numerador: Any,
    denominador: Any,
    padrao: float = 0.0,
) -> float:
    """
    Realiza uma divisão protegida contra zero.
    """

    numero_numerador = _normalizar_numero(
        numerador,
    )

    numero_denominador = _normalizar_numero(
        denominador,
    )

    if numero_denominador == 0:
        return padrao

    resultado = (
        numero_numerador
        / numero_denominador
    )

    if not math.isfinite(
        resultado,
    ):
        return padrao

    return resultado


def _extrair_snapshot(
    surebet: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extrai somente apostas válidas do snapshot.
    """

    return [
        item
        for item in _normalizar_lista(
            surebet.get(
                "snapshot",
            )
        )
        if isinstance(
            item,
            dict,
        )
    ]


def _extrair_odd(
    item: dict[str, Any],
) -> float:
    """
    Extrai o valor atual de uma odd.
    """

    candidatos = (
        item.get(
            "valor_atual",
        ),
        item.get(
            "odd",
        ),
        item.get(
            "price",
        ),
    )

    for candidato in candidatos:
        if candidato is None:
            continue

        valor = _normalizar_numero(
            candidato,
        )

        if valor > 0:
            return valor

    return 0.0


def _extrair_casa(
    item: dict[str, Any],
) -> str:
    """
    Extrai o nome da casa da aposta.
    """

    return _normalizar_texto(
        item.get(
            "casa",
            item.get(
                "bookmaker",
                item.get(
                    "bookmaker_nome",
                ),
            ),
        ),
        "",
    )


def _extrair_engine(
    surebet: dict[str, Any],
    nome: str,
) -> dict[str, Any]:
    """
    Obtém o resultado de uma engine.
    """

    return _normalizar_objeto(
        surebet.get(
            nome,
        )
    )


def _extrair_metrics(
    engine: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o bloco de métricas de uma engine.
    """

    return _normalizar_objeto(
        engine.get(
            "metrics",
        )
    )


def _obter_primeiro_numero(
    *valores: Any,
    padrao: float = 0.0,
) -> float:
    """
    Retorna o primeiro número válido informado.
    """

    for valor in valores:
        if valor is None:
            continue

        try:
            numero = float(
                valor,
            )

        except (
            TypeError,
            ValueError,
        ):
            continue

        if math.isfinite(
            numero,
        ):
            return numero

    return padrao


def _calcular_estatisticas_odds(
    snapshot: list[dict[str, Any]],
) -> dict[str, float]:
    """
    Calcula estatísticas básicas das odds.
    """

    valores = [
        _extrair_odd(
            item,
        )
        for item in snapshot
    ]

    valores = [
        valor
        for valor in valores
        if valor > 0
    ]

    if not valores:
        return {
            "odd_media": 0.0,
            "odd_minima": 0.0,
            "odd_maxima": 0.0,
            "dispersao_odds": 0.0,
        }

    quantidade = len(
        valores,
    )

    media = sum(
        valores,
    ) / quantidade

    minimo = min(
        valores,
    )

    maximo = max(
        valores,
    )

    if quantidade >= 2:
        variancia = sum(
            (
                valor
                - media
            )
            ** 2
            for valor in valores
        ) / quantidade

        desvio = math.sqrt(
            variancia,
        )

        dispersao = (
            desvio
            / media
            * 100
            if media > 0
            else 0.0
        )

    else:
        dispersao = 0.0

    return {
        "odd_media": media,
        "odd_minima": minimo,
        "odd_maxima": maximo,
        "dispersao_odds": dispersao,
    }


def _obter_quantidade_casas(
    surebet: dict[str, Any],
    snapshot: list[dict[str, Any]],
) -> int:
    """
    Obtém a quantidade de casas únicas.
    """

    casas: set[str] = set()

    for casa in _normalizar_lista(
        surebet.get(
            "casas_utilizadas",
        )
    ):
        nome = _normalizar_texto(
            casa,
            "",
        )

        if nome:
            casas.add(
                nome,
            )

    for item in snapshot:
        nome = _extrair_casa(
            item,
        )

        if nome:
            casas.add(
                nome,
            )

    if casas:
        return len(
            casas,
        )

    return _normalizar_inteiro(
        surebet.get(
            "quantidade_casas",
        )
    )


def _obter_lucro_percentual(
    surebet: dict[str, Any],
    opportunity_metrics: dict[str, Any],
) -> float:
    """
    Obtém ou calcula o lucro percentual.
    """

    valor = _obter_primeiro_numero(
        surebet.get(
            "lucro_percentual",
        ),
        opportunity_metrics.get(
            "lucro_percentual",
        ),
        padrao=0.0,
    )

    if valor != 0:
        return valor

    investimento = _normalizar_numero(
        surebet.get(
            "investimento_total",
        )
    )

    retorno = _normalizar_numero(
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


def _obter_roi(
    surebet: dict[str, Any],
    opportunity_metrics: dict[str, Any],
    lucro_percentual: float,
) -> float:
    """
    Obtém ou calcula o ROI.
    """

    valor = _obter_primeiro_numero(
        surebet.get(
            "roi_percentual",
        ),
        opportunity_metrics.get(
            "roi_percentual",
        ),
        padrao=0.0,
    )

    if valor != 0:
        return valor

    return lucro_percentual


def _obter_margem(
    surebet: dict[str, Any],
    opportunity_metrics: dict[str, Any],
    lucro_percentual: float,
) -> float:
    """
    Obtém ou calcula a margem matemática.
    """

    valor = _obter_primeiro_numero(
        surebet.get(
            "margem_percentual",
        ),
        opportunity_metrics.get(
            "margem_percentual",
        ),
        padrao=0.0,
    )

    if valor != 0:
        return valor

    soma_probabilidades = _normalizar_numero(
        surebet.get(
            "soma_probabilidades",
        )
    )

    if soma_probabilidades > 0:
        return max(
            0.0,
            (
                1.0
                - soma_probabilidades
            )
            * 100,
        )

    return max(
        0.0,
        lucro_percentual,
    )


def extrair_features(
    surebet: dict[str, Any],
) -> dict[str, float]:
    """
    Extrai todas as features numéricas utilizadas
    pelo Similarity Engine.

    A ordem final das features é definida por
    FEATURE_NAMES.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    snapshot = _extrair_snapshot(
        surebet,
    )

    opportunity_engine = _extrair_engine(
        surebet,
        "opportunity_engine",
    )

    risk_engine = _extrair_engine(
        surebet,
        "risk_engine",
    )

    volatility_engine = _extrair_engine(
        surebet,
        "volatility_engine",
    )

    consensus_engine = _extrair_engine(
        surebet,
        "consensus_engine",
    )

    trend_engine = _extrair_engine(
        surebet,
        "trend_engine",
    )

    prediction_center = _normalizar_objeto(
        surebet.get(
            "prediction_center",
        )
    )

    opportunity_metrics = _extrair_metrics(
        opportunity_engine,
    )

    risk_metrics = _extrair_metrics(
        risk_engine,
    )

    volatility_metrics = _extrair_metrics(
        volatility_engine,
    )

    consensus_metrics = _extrair_metrics(
        consensus_engine,
    )

    trend_metrics = _extrair_metrics(
        trend_engine,
    )

    prediction_indicators = _normalizar_objeto(
        prediction_center.get(
            "indicadores",
        )
    )

    lucro_percentual = _obter_lucro_percentual(
        surebet,
        opportunity_metrics,
    )

    roi_percentual = _obter_roi(
        surebet,
        opportunity_metrics,
        lucro_percentual,
    )

    margem_percentual = _obter_margem(
        surebet,
        opportunity_metrics,
        lucro_percentual,
    )

    investimento_total = _obter_primeiro_numero(
        surebet.get(
            "investimento_total",
        ),
        opportunity_metrics.get(
            "investimento_total",
        ),
        padrao=0.0,
    )

    retorno_garantido = _obter_primeiro_numero(
        surebet.get(
            "retorno_garantido",
        ),
        opportunity_metrics.get(
            "retorno_garantido",
        ),
        padrao=0.0,
    )

    lucro_estimado = _obter_primeiro_numero(
        surebet.get(
            "lucro_estimado",
        ),
        opportunity_metrics.get(
            "lucro_estimado",
        ),
        padrao=(
            retorno_garantido
            - investimento_total
        ),
    )

    survival_probability = _obter_primeiro_numero(
        surebet.get(
            "survival_probability",
        ),
        risk_metrics.get(
            "survival_probability",
        ),
        prediction_center.get(
            "survival_probability",
        ),
        padrao=0.0,
    )

    disappearance_probability = _obter_primeiro_numero(
        surebet.get(
            "disappearance_probability",
        ),
        risk_metrics.get(
            "disappearance_probability",
        ),
        prediction_center.get(
            "disappearance_probability",
        ),
        padrao=0.0,
    )

    improvement_probability = _obter_primeiro_numero(
        surebet.get(
            "improvement_probability",
        ),
        prediction_center.get(
            "improvement_probability",
        ),
        padrao=0.0,
    )

    estimated_lifetime_minutes = _obter_primeiro_numero(
        surebet.get(
            "estimated_lifetime_minutes",
        ),
        prediction_center.get(
            "estimated_lifetime_minutes",
        ),
        padrao=0.0,
    )

    opportunity_score = _obter_primeiro_numero(
        surebet.get(
            "opportunity_engine_score",
        ),
        opportunity_engine.get(
            "score",
        ),
        surebet.get(
            "opportunity_score",
        ),
        padrao=0.0,
    )

    risk_score = _obter_primeiro_numero(
        surebet.get(
            "risk_engine_score",
        ),
        risk_engine.get(
            "score",
        ),
        padrao=0.0,
    )

    volatility_score = _obter_primeiro_numero(
        surebet.get(
            "volatility_engine_score",
        ),
        volatility_engine.get(
            "score",
        ),
        risk_metrics.get(
            "volatility_index",
        ),
        padrao=0.0,
    )

    consensus_score = _obter_primeiro_numero(
        surebet.get(
            "consensus_engine_score",
        ),
        consensus_engine.get(
            "score",
        ),
        padrao=0.0,
    )

    trend_score = _obter_primeiro_numero(
        surebet.get(
            "trend_engine_score",
        ),
        trend_engine.get(
            "score",
        ),
        padrao=0.0,
    )

    trend_directional_score = _obter_primeiro_numero(
        surebet.get(
            "trend_engine_directional_score",
        ),
        trend_engine.get(
            "directional_score",
        ),
        padrao=0.0,
    )

    quantidade_casas = _obter_quantidade_casas(
        surebet,
        snapshot,
    )

    quantidade_apostas = max(
        len(
            snapshot,
        ),
        _normalizar_inteiro(
            surebet.get(
                "quantidade_apostas",
            )
        ),
    )

    quantidade_mudancas = _normalizar_inteiro(
        _obter_primeiro_numero(
            surebet.get(
                "quantidade_mudancas",
            ),
            volatility_metrics.get(
                "total_mudancas",
            ),
            trend_metrics.get(
                "total_mudancas",
            ),
            padrao=0.0,
        )
    )

    odds_em_alerta = _normalizar_inteiro(
        _obter_primeiro_numero(
            surebet.get(
                "odds_em_alerta",
            ),
            risk_metrics.get(
                "odds_em_alerta",
            ),
            prediction_indicators.get(
                "odds_em_alerta",
            ),
            padrao=0.0,
        )
    )

    tendencias_subindo = _normalizar_inteiro(
        _obter_primeiro_numero(
            surebet.get(
                "tendencias_subindo",
            ),
            trend_metrics.get(
                "tendencias_subindo",
            ),
            risk_metrics.get(
                "tendencias_subindo",
            ),
            prediction_indicators.get(
                "tendencias_subindo",
            ),
            padrao=0.0,
        )
    )

    tendencias_caindo = _normalizar_inteiro(
        _obter_primeiro_numero(
            surebet.get(
                "tendencias_caindo",
            ),
            trend_metrics.get(
                "tendencias_caindo",
            ),
            risk_metrics.get(
                "tendencias_caindo",
            ),
            prediction_indicators.get(
                "tendencias_caindo",
            ),
            padrao=0.0,
        )
    )

    tendencias_estaveis = _normalizar_inteiro(
        _obter_primeiro_numero(
            surebet.get(
                "tendencias_estaveis",
            ),
            trend_metrics.get(
                "tendencias_estaveis",
            ),
            risk_metrics.get(
                "tendencias_estaveis",
            ),
            prediction_indicators.get(
                "tendencias_estaveis",
            ),
            padrao=0.0,
        )
    )

    tendencias_indefinidas = _normalizar_inteiro(
        _obter_primeiro_numero(
            surebet.get(
                "tendencias_indefinidas",
            ),
            trend_metrics.get(
                "tendencias_indefinidas",
            ),
            risk_metrics.get(
                "tendencias_indefinidas",
            ),
            prediction_indicators.get(
                "tendencias_indefinidas",
            ),
            padrao=0.0,
        )
    )

    total_tendencias = (
        tendencias_subindo
        + tendencias_caindo
        + tendencias_estaveis
        + tendencias_indefinidas
    )

    confianca_media_previsoes = _obter_primeiro_numero(
        surebet.get(
            "confianca_media_previsoes",
        ),
        risk_metrics.get(
            "confianca_media_previsoes",
        ),
        padrao=0.0,
    )

    consenso_direcional = _obter_primeiro_numero(
        trend_metrics.get(
            "consenso_direcional",
        ),
        surebet.get(
            "consenso_direcional",
        ),
        padrao=0.0,
    )

    amplitude_media = _obter_primeiro_numero(
        volatility_metrics.get(
            "amplitude_media_percentual",
        ),
        consensus_metrics.get(
            "amplitude_media_percentual",
        ),
        surebet.get(
            "amplitude_media_percentual",
        ),
        padrao=0.0,
    )

    coeficiente_variacao = _obter_primeiro_numero(
        volatility_metrics.get(
            "coeficiente_variacao_medio",
        ),
        consensus_metrics.get(
            "coeficiente_variacao_medio",
        ),
        surebet.get(
            "coeficiente_variacao_medio",
        ),
        padrao=0.0,
    )

    maior_variacao = _obter_primeiro_numero(
        volatility_metrics.get(
            "maior_variacao_percentual",
        ),
        surebet.get(
            "maior_variacao_percentual",
        ),
        padrao=0.0,
    )

    estatisticas_odds = _calcular_estatisticas_odds(
        snapshot,
    )

    return {
        "lucro_percentual": lucro_percentual,
        "roi_percentual": roi_percentual,
        "margem_percentual": margem_percentual,
        "soma_probabilidades": _normalizar_numero(
            surebet.get(
                "soma_probabilidades",
                opportunity_metrics.get(
                    "soma_probabilidades",
                ),
            )
        ),
        "investimento_total": investimento_total,
        "retorno_garantido": retorno_garantido,
        "lucro_estimado": lucro_estimado,
        "survival_probability": survival_probability,
        "disappearance_probability": (
            disappearance_probability
        ),
        "improvement_probability": improvement_probability,
        "estimated_lifetime_minutes": (
            estimated_lifetime_minutes
        ),
        "opportunity_engine_score": opportunity_score,
        "risk_engine_score": risk_score,
        "volatility_engine_score": volatility_score,
        "consensus_engine_score": consensus_score,
        "trend_engine_score": trend_score,
        "trend_directional_score": trend_directional_score,
        "ai_recommendation_score": _normalizar_numero(
            surebet.get(
                "ai_recommendation_score",
            )
        ),
        "decision_score": _normalizar_numero(
            surebet.get(
                "decision_score",
            )
        ),
        "prediction_score": _obter_primeiro_numero(
            surebet.get(
                "prediction_score",
            ),
            prediction_center.get(
                "prediction_score",
            ),
            padrao=0.0,
        ),
        "quantidade_casas": float(
            quantidade_casas,
        ),
        "quantidade_apostas": float(
            quantidade_apostas,
        ),
        "quantidade_mudancas": float(
            quantidade_mudancas,
        ),
        "odds_em_alerta": float(
            odds_em_alerta,
        ),
        "tendencias_subindo": float(
            tendencias_subindo,
        ),
        "tendencias_caindo": float(
            tendencias_caindo,
        ),
        "tendencias_estaveis": float(
            tendencias_estaveis,
        ),
        "tendencias_indefinidas": float(
            tendencias_indefinidas,
        ),
        "confianca_media_previsoes": (
            confianca_media_previsoes
        ),
        "consenso_direcional": consenso_direcional,
        "amplitude_media_percentual": amplitude_media,
        "coeficiente_variacao_medio": (
            coeficiente_variacao
        ),
        "maior_variacao_percentual": maior_variacao,
        "odd_media": estatisticas_odds[
            "odd_media"
        ],
        "odd_minima": estatisticas_odds[
            "odd_minima"
        ],
        "odd_maxima": estatisticas_odds[
            "odd_maxima"
        ],
        "dispersao_odds": estatisticas_odds[
            "dispersao_odds"
        ],
        "proporcao_tendencias_subindo": _dividir_seguro(
            tendencias_subindo,
            total_tendencias,
        ),
        "proporcao_tendencias_caindo": _dividir_seguro(
            tendencias_caindo,
            total_tendencias,
        ),
        "proporcao_alertas": _dividir_seguro(
            odds_em_alerta,
            quantidade_apostas,
        ),
        "proporcao_casas_por_aposta": _dividir_seguro(
            quantidade_casas,
            quantidade_apostas,
        ),
        "ativa": (
            1.0
            if _normalizar_booleano(
                surebet.get(
                    "ativa",
                    True,
                )
            )
            else 0.0
        ),
    }


def _normalizar_percentual(
    valor: Any,
    maximo: float = 100.0,
) -> float:
    """
    Normaliza um percentual para o intervalo 0–1.
    """

    return _limitar(
        _normalizar_numero(
            valor,
        )
        / maximo
    )


def _normalizar_valor(
    nome: str,
    valor: Any,
) -> float:
    """
    Normaliza uma feature conforme sua natureza.
    """

    numero = _normalizar_numero(
        valor,
    )

    if nome in {
        "lucro_percentual",
        "roi_percentual",
        "margem_percentual",
    }:
        return _limitar(
            numero / 15,
        )

    if nome == "soma_probabilidades":
        if numero <= 0:
            return 0.0

        return _limitar(
            numero / 1.20,
        )

    if nome in {
        "survival_probability",
        "disappearance_probability",
        "improvement_probability",
        "opportunity_engine_score",
        "risk_engine_score",
        "volatility_engine_score",
        "consensus_engine_score",
        "trend_engine_score",
        "ai_recommendation_score",
        "decision_score",
        "prediction_score",
        "confianca_media_previsoes",
        "consenso_direcional",
    }:
        return _normalizar_percentual(
            numero,
        )

    if nome == "trend_directional_score":
        return _limitar(
            (
                numero
                + 100
            )
            / 200,
        )

    if nome == "estimated_lifetime_minutes":
        return _limitar(
            numero / 60,
        )

    if nome in {
        "investimento_total",
        "retorno_garantido",
    }:
        return _limitar(
            numero / 5000,
        )

    if nome == "lucro_estimado":
        return _limitar(
            (
                numero
                + 500
            )
            / 1000,
        )

    if nome == "quantidade_casas":
        return _limitar(
            numero / 10,
        )

    if nome == "quantidade_apostas":
        return _limitar(
            numero / 20,
        )

    if nome == "quantidade_mudancas":
        return _limitar(
            numero / 30,
        )

    if nome == "odds_em_alerta":
        return _limitar(
            numero / 10,
        )

    if nome in {
        "tendencias_subindo",
        "tendencias_caindo",
        "tendencias_estaveis",
        "tendencias_indefinidas",
    }:
        return _limitar(
            numero / 20,
        )

    if nome in {
        "amplitude_media_percentual",
        "coeficiente_variacao_medio",
        "maior_variacao_percentual",
        "dispersao_odds",
    }:
        return _limitar(
            numero / 20,
        )

    if nome in {
        "odd_media",
        "odd_minima",
        "odd_maxima",
    }:
        return _limitar(
            numero / 20,
        )

    if nome in {
        "proporcao_tendencias_subindo",
        "proporcao_tendencias_caindo",
        "proporcao_alertas",
        "proporcao_casas_por_aposta",
        "ativa",
    }:
        return _limitar(
            numero,
        )

    return _limitar(
        numero,
    )


def normalizar_features(
    features: dict[str, Any],
) -> dict[str, float]:
    """
    Normaliza todas as features utilizando a ordem
    e as regras estáveis deste módulo.
    """

    if not isinstance(
        features,
        dict,
    ):
        raise TypeError(
            "As features devem ser um dicionário.",
        )

    return {
        nome: round(
            _normalizar_valor(
                nome,
                features.get(
                    nome,
                    0.0,
                ),
            ),
            8,
        )
        for nome in FEATURE_NAMES
    }


def criar_vetor(
    features_normalizadas: dict[str, Any],
) -> list[float]:
    """
    Cria o vetor na ordem fixa de FEATURE_NAMES.
    """

    return [
        round(
            _normalizar_numero(
                features_normalizadas.get(
                    nome,
                    0.0,
                )
            ),
            8,
        )
        for nome in FEATURE_NAMES
    ]


def validar_vetor(
    vetor: Iterable[Any],
) -> dict[str, Any]:
    """
    Valida tamanho, tipo e limites do vetor.
    """

    valores = list(
        vetor,
    )

    erros: list[str] = []

    if len(
        valores,
    ) != len(
        FEATURE_NAMES,
    ):
        erros.append(
            "O vetor possui tamanho diferente "
            "do schema configurado."
        )

    for indice, valor in enumerate(
        valores,
    ):
        numero = _normalizar_numero(
            valor,
            float("nan"),
        )

        if not math.isfinite(
            numero,
        ):
            erros.append(
                f"Valor inválido na posição {indice}."
            )

            continue

        if numero < 0 or numero > 1:
            erros.append(
                "Valor fora do intervalo 0–1 na "
                f"posição {indice}: {numero}."
            )

    return {
        "valido": not erros,
        "tamanho_esperado": len(
            FEATURE_NAMES,
        ),
        "tamanho_recebido": len(
            valores,
        ),
        "erros": erros,
    }


def obter_metadata(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrai os metadados que não fazem parte do vetor.
    """

    snapshot = _extrair_snapshot(
        surebet,
    )

    casas = sorted(
        {
            nome
            for nome in (
                _extrair_casa(
                    item,
                )
                for item in snapshot
            )
            if nome
        }
    )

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
        "status": _normalizar_texto(
            surebet.get(
                "status",
            ),
        ),
        "ativa": _normalizar_booleano(
            surebet.get(
                "ativa",
                True,
            )
        ),
        "casas": casas,
        "resultado_observado": surebet.get(
            "resultado_observado",
        ),
        "sobreviveu": surebet.get(
            "sobreviveu",
        ),
        "tempo_vida_real_minutos": surebet.get(
            "tempo_vida_real_minutos",
        ),
        "lucro_final_percentual": surebet.get(
            "lucro_final_percentual",
        ),
        "registrado_em": surebet.get(
            "registrado_em",
        ),
    }


def construir_feature_vector(
    surebet: dict[str, Any],
) -> FeatureVector:
    """
    Constrói o vetor completo de uma surebet.
    """

    raw_features = extrair_features(
        surebet,
    )

    normalized_features = normalizar_features(
        raw_features,
    )

    vector = criar_vetor(
        normalized_features,
    )

    validacao = validar_vetor(
        vector,
    )

    if not validacao[
        "valido"
    ]:
        raise ValueError(
            "Feature Vector inválido: "
            + "; ".join(
                validacao[
                    "erros"
                ]
            )
        )

    return FeatureVector(
        version=FEATURE_VECTOR_VERSION,
        feature_names=list(
            FEATURE_NAMES,
        ),
        raw_features=raw_features,
        normalized_features=(
            normalized_features
        ),
        vector=vector,
        metadata=obter_metadata(
            surebet,
        ),
    )


def vetorizar(
    surebet: dict[str, Any],
) -> list[float]:
    """
    Retorna somente o vetor normalizado.
    """

    return construir_feature_vector(
        surebet,
    ).vector


def vetorizar_com_metadata(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Retorna o vetor e seus metadados.
    """

    resultado = construir_feature_vector(
        surebet,
    )

    return resultado.to_dict()


def obter_schema_feature_vector() -> dict[str, Any]:
    """
    Retorna o contrato atual do Feature Vector.
    """

    return {
        "version": FEATURE_VECTOR_VERSION,
        "quantidade_features": len(
            FEATURE_NAMES,
        ),
        "feature_names": list(
            FEATURE_NAMES,
        ),
        "intervalo_normalizado": [
            0.0,
            1.0,
        ],
    }


class FeatureVectorBuilder:
    """
    Interface orientada a objetos para construção
    dos vetores de similaridade.
    """

    version = FEATURE_VECTOR_VERSION

    @property
    def feature_names(
        self,
    ) -> list[str]:
        """
        Retorna a ordem atual das features.
        """

        return list(
            FEATURE_NAMES,
        )

    @property
    def vector_size(
        self,
    ) -> int:
        """
        Retorna o tamanho fixo do vetor.
        """

        return len(
            FEATURE_NAMES,
        )

    def extract(
        self,
        surebet: dict[str, Any],
    ) -> dict[str, float]:
        """
        Extrai as features brutas.
        """

        return extrair_features(
            surebet,
        )

    def normalize(
        self,
        features: dict[str, Any],
    ) -> dict[str, float]:
        """
        Normaliza um conjunto de features.
        """

        return normalizar_features(
            features,
        )

    def build(
        self,
        surebet: dict[str, Any],
    ) -> FeatureVector:
        """
        Constrói o Feature Vector completo.
        """

        return construir_feature_vector(
            surebet,
        )

    def vectorize(
        self,
        surebet: dict[str, Any],
    ) -> list[float]:
        """
        Retorna somente o vetor numérico.
        """

        return vetorizar(
            surebet,
        )

    def validate(
        self,
        vector: Iterable[Any],
    ) -> dict[str, Any]:
        """
        Valida um vetor existente.
        """

        return validar_vetor(
            vector,
        )

    def schema(
        self,
    ) -> dict[str, Any]:
        """
        Retorna o schema do vetor.
        """

        return obter_schema_feature_vector()