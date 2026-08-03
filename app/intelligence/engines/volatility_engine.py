from __future__ import annotations

import math
from statistics import mean, pstdev
from typing import Any


VOLATILITY_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = (
    "DADOS_INSUFICIENTES"
)

VOLATILIDADE_MUITO_BAIXA = "MUITO_BAIXA"
VOLATILIDADE_BAIXA = "BAIXA"
VOLATILIDADE_MODERADA = "MODERADA"
VOLATILIDADE_ALTA = "ALTA"
VOLATILIDADE_MUITO_ALTA = "MUITO_ALTA"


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
    Converte um valor em inteiro não negativo.
    """

    try:
        numero = int(
            float(valor),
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
    Normaliza campos textuais.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    """
    Retorna apenas listas válidas.
    """

    return (
        valor
        if isinstance(
            valor,
            list,
        )
        else []
    )


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna apenas dicionários válidos.
    """

    return (
        valor
        if isinstance(
            valor,
            dict,
        )
        else {}
    )


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro de um intervalo.
    """

    return max(
        minimo,
        min(
            maximo,
            valor,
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


def _extrair_snapshot(
    surebet: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extrai apenas registros válidos do snapshot.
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


def _extrair_historico_item(
    item: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extrai o histórico de uma odd quando existir.
    """

    candidatos = [
        item.get(
            "historico",
        ),
        item.get(
            "history",
        ),
        item.get(
            "timeline",
        ),
    ]

    for candidato in candidatos:
        if isinstance(
            candidato,
            list,
        ):
            return [
                registro
                for registro in candidato
                if isinstance(
                    registro,
                    dict,
                )
            ]

    return []


def _extrair_valor_historico(
    registro: dict[str, Any],
) -> float:
    """
    Extrai o valor da odd em um registro histórico.
    """

    candidatos = [
        registro.get(
            "valor",
        ),
        registro.get(
            "odd",
        ),
        registro.get(
            "price",
        ),
        registro.get(
            "valor_atual",
        ),
    ]

    for candidato in candidatos:
        if candidato is not None:
            valor = _normalizar_numero(
                candidato,
            )

            if valor > 0:
                return valor

    return 0.0


def _extrair_valor_atual(
    item: dict[str, Any],
) -> float:
    """
    Extrai o valor atual da odd.
    """

    candidatos = [
        item.get(
            "valor_atual",
        ),
        item.get(
            "odd",
        ),
        item.get(
            "price",
        ),
    ]

    for candidato in candidatos:
        if candidato is not None:
            valor = _normalizar_numero(
                candidato,
            )

            if valor > 0:
                return valor

    return 0.0


def _extrair_variacao_percentual(
    item: dict[str, Any],
) -> float:
    """
    Extrai uma variação percentual já calculada.
    """

    trend = _normalizar_objeto(
        item.get(
            "trend",
        )
    )

    intelligence = _normalizar_objeto(
        item.get(
            "trend_intelligence",
        )
    )

    previsao = _normalizar_objeto(
        item.get(
            "previsao",
        )
    )

    candidatos = [
        item.get(
            "variacao_percentual",
        ),
        trend.get(
            "variacao_percentual",
        ),
        trend.get(
            "variacao",
        ),
        intelligence.get(
            "variacao_percentual",
        ),
        previsao.get(
            "variacao_media_percentual",
        ),
    ]

    for candidato in candidatos:
        if candidato is not None:
            return _normalizar_numero(
                candidato,
            )

    return 0.0


def _extrair_quantidade_mudancas(
    item: dict[str, Any],
) -> int:
    """
    Extrai a quantidade de mudanças da odd.
    """

    trend = _normalizar_objeto(
        item.get(
            "trend",
        )
    )

    intelligence = _normalizar_objeto(
        item.get(
            "trend_intelligence",
        )
    )

    candidatos = [
        item.get(
            "quantidade_mudancas",
        ),
        trend.get(
            "quantidade_mudancas",
        ),
        intelligence.get(
            "quantidade_mudancas",
        ),
    ]

    for candidato in candidatos:
        if candidato is not None:
            return _normalizar_inteiro(
                candidato,
            )

    historico = _extrair_historico_item(
        item,
    )

    if len(
        historico,
    ) >= 2:
        return len(
            historico,
        ) - 1

    return 0


def _extrair_direcao(
    item: dict[str, Any],
) -> str:
    """
    Extrai a direção atual da odd.
    """

    trend = _normalizar_objeto(
        item.get(
            "trend",
        )
    )

    previsao = _normalizar_objeto(
        item.get(
            "previsao",
        )
    )

    return _normalizar_texto(
        trend.get(
            "direcao",
            previsao.get(
                "movimento_estimado",
                item.get(
                    "tendencia",
                ),
            ),
        ),
        "INDEFINIDA",
    ).upper()


def _calcular_variacoes_historico(
    valores: list[float],
) -> list[float]:
    """
    Calcula variações percentuais entre pontos
    consecutivos de uma série histórica.
    """

    variacoes: list[float] = []

    for anterior, atual in zip(
        valores,
        valores[1:],
    ):
        if anterior <= 0:
            continue

        variacao = (
            (
                atual
                - anterior
            )
            / anterior
        ) * 100

        if math.isfinite(
            variacao,
        ):
            variacoes.append(
                variacao,
            )

    return variacoes


def _calcular_amplitude_percentual(
    valores: list[float],
) -> float:
    """
    Calcula a amplitude relativa da série.
    """

    valores_validos = [
        valor
        for valor in valores
        if valor > 0
    ]

    if len(
        valores_validos,
    ) < 2:
        return 0.0

    minimo = min(
        valores_validos,
    )

    maximo = max(
        valores_validos,
    )

    media_valores = mean(
        valores_validos,
    )

    if media_valores <= 0:
        return 0.0

    return (
        (
            maximo
            - minimo
        )
        / media_valores
    ) * 100


def _calcular_coeficiente_variacao(
    valores: list[float],
) -> float:
    """
    Calcula o coeficiente de variação da série.
    """

    valores_validos = [
        valor
        for valor in valores
        if valor > 0
    ]

    if len(
        valores_validos,
    ) < 2:
        return 0.0

    media_valores = mean(
        valores_validos,
    )

    if media_valores <= 0:
        return 0.0

    desvio = pstdev(
        valores_validos,
    )

    return (
        desvio
        / media_valores
    ) * 100


def _analisar_item(
    item: dict[str, Any],
) -> dict[str, Any]:
    """
    Analisa a volatilidade de uma odd individual.
    """

    historico = _extrair_historico_item(
        item,
    )

    valores_historicos = [
        _extrair_valor_historico(
            registro,
        )
        for registro in historico
    ]

    valores_historicos = [
        valor
        for valor in valores_historicos
        if valor > 0
    ]

    valor_atual = _extrair_valor_atual(
        item,
    )

    if (
        valor_atual > 0
        and (
            not valores_historicos
            or valores_historicos[-1]
            != valor_atual
        )
    ):
        valores_historicos.append(
            valor_atual,
        )

    variacoes_historicas = (
        _calcular_variacoes_historico(
            valores_historicos,
        )
    )

    variacao_informada = (
        _extrair_variacao_percentual(
            item,
        )
    )

    if (
        variacao_informada != 0
        and not variacoes_historicas
    ):
        variacoes_historicas = [
            variacao_informada,
        ]

    variacoes_absolutas = [
        abs(
            variacao,
        )
        for variacao in variacoes_historicas
    ]

    media_variacao = (
        mean(
            variacoes_absolutas,
        )
        if variacoes_absolutas
        else 0.0
    )

    maior_variacao = (
        max(
            variacoes_absolutas,
        )
        if variacoes_absolutas
        else 0.0
    )

    desvio_variacoes = (
        pstdev(
            variacoes_historicas,
        )
        if len(
            variacoes_historicas,
        )
        >= 2
        else 0.0
    )

    amplitude = (
        _calcular_amplitude_percentual(
            valores_historicos,
        )
    )

    coeficiente_variacao = (
        _calcular_coeficiente_variacao(
            valores_historicos,
        )
    )

    quantidade_mudancas = (
        _extrair_quantidade_mudancas(
            item,
        )
    )

    score_movimento = _limitar(
        media_variacao * 12
        + maior_variacao * 6,
    )

    score_dispersao = _limitar(
        coeficiente_variacao * 8
        + amplitude * 4,
    )

    score_frequencia = _limitar(
        quantidade_mudancas * 7,
    )

    score_instabilidade = _limitar(
        desvio_variacoes * 10,
    )

    score_item = _limitar(
        score_movimento * 0.40
        + score_dispersao * 0.25
        + score_frequencia * 0.20
        + score_instabilidade * 0.15,
    )

    return {
        "score": score_item,
        "valor_atual": valor_atual,
        "pontos_historicos": len(
            valores_historicos,
        ),
        "quantidade_mudancas": (
            quantidade_mudancas
        ),
        "media_variacao_absoluta": (
            media_variacao
        ),
        "maior_variacao_absoluta": (
            maior_variacao
        ),
        "desvio_variacoes": (
            desvio_variacoes
        ),
        "amplitude_percentual": (
            amplitude
        ),
        "coeficiente_variacao": (
            coeficiente_variacao
        ),
        "direcao": _extrair_direcao(
            item,
        ),
        "componentes": {
            "movimento": (
                score_movimento
            ),
            "dispersao": (
                score_dispersao
            ),
            "frequencia": (
                score_frequencia
            ),
            "instabilidade": (
                score_instabilidade
            ),
        },
    }


def _classificar_volatilidade(
    score: float,
) -> str:
    """
    Classifica a volatilidade pelo score.
    """

    if score <= 15:
        return VOLATILIDADE_MUITO_BAIXA

    if score <= 30:
        return VOLATILIDADE_BAIXA

    if score <= 50:
        return VOLATILIDADE_MODERADA

    if score <= 70:
        return VOLATILIDADE_ALTA

    return VOLATILIDADE_MUITO_ALTA


def _obter_confianca(
    *,
    quantidade_itens: int,
    pontos_historicos: int,
    itens_com_historico: int,
    quantidade_mudancas: int,
) -> str:
    """
    Mede a confiança da própria análise.
    """

    pontos = 0

    if quantidade_itens > 0:
        pontos += 20

    if quantidade_itens >= 2:
        pontos += 15

    if pontos_historicos >= 6:
        pontos += 25
    elif pontos_historicos >= 3:
        pontos += 15

    if itens_com_historico >= 2:
        pontos += 20
    elif itens_com_historico == 1:
        pontos += 10

    if quantidade_mudancas >= 5:
        pontos += 20
    elif quantidade_mudancas >= 2:
        pontos += 10

    if pontos >= 85:
        return "MUITO_ALTA"

    if pontos >= 65:
        return "ALTA"

    if pontos >= 45:
        return "MEDIA"

    if pontos >= 25:
        return "BAIXA"

    return "MUITO_BAIXA"


def _gerar_fatores_volatilidade(
    *,
    score: float,
    maior_variacao: float,
    amplitude_media: float,
    quantidade_mudancas: int,
    direcoes: dict[str, int],
) -> list[str]:
    """
    Gera fatores que indicam volatilidade.
    """

    fatores: list[str] = []

    if score >= 70:
        fatores.append(
            "A combinação dos indicadores aponta "
            "volatilidade muito elevada."
        )
    elif score >= 50:
        fatores.append(
            "A oportunidade apresenta volatilidade "
            "elevada."
        )

    if maior_variacao >= 3:
        fatores.append(
            "Foi identificada variação brusca "
            "nas odds."
        )
    elif maior_variacao >= 1:
        fatores.append(
            "Há movimentos relevantes nas odds."
        )

    if amplitude_media >= 4:
        fatores.append(
            "A amplitude observada entre valores "
            "é elevada."
        )

    if quantidade_mudancas >= 8:
        fatores.append(
            "As odds mudaram com alta frequência."
        )
    elif quantidade_mudancas >= 4:
        fatores.append(
            "As odds apresentam frequência moderada "
            "de mudanças."
        )

    if (
        direcoes["subindo"] > 0
        and direcoes["caindo"] > 0
    ):
        fatores.append(
            "As odds apresentam movimentos em "
            "direções opostas."
        )

    return fatores


def _gerar_fatores_estabilidade(
    *,
    score: float,
    maior_variacao: float,
    amplitude_media: float,
    quantidade_mudancas: int,
    direcoes: dict[str, int],
) -> list[str]:
    """
    Gera fatores que indicam estabilidade.
    """

    fatores: list[str] = []

    if score <= 15:
        fatores.append(
            "Os indicadores apontam alta estabilidade."
        )
    elif score <= 30:
        fatores.append(
            "As odds apresentam baixa volatilidade."
        )

    if maior_variacao < 0.5:
        fatores.append(
            "Não foram identificadas variações "
            "bruscas."
        )

    if amplitude_media < 1:
        fatores.append(
            "A amplitude média das odds é reduzida."
        )

    if quantidade_mudancas <= 2:
        fatores.append(
            "A frequência de mudanças é baixa."
        )

    if direcoes["caindo"] == 0:
        fatores.append(
            "Não existem odds com tendência de queda."
        )

    return fatores


def _gerar_resumo(
    classificacao: str,
) -> str:
    """
    Gera um resumo legível.
    """

    if classificacao == VOLATILIDADE_MUITO_BAIXA:
        return (
            "As odds apresentam volatilidade muito "
            "baixa e comportamento estável."
        )

    if classificacao == VOLATILIDADE_BAIXA:
        return (
            "As odds apresentam baixa volatilidade."
        )

    if classificacao == VOLATILIDADE_MODERADA:
        return (
            "As odds apresentam volatilidade moderada "
            "e devem ser monitoradas."
        )

    if classificacao == VOLATILIDADE_ALTA:
        return (
            "As odds apresentam volatilidade alta e "
            "podem mudar rapidamente."
        )

    return (
        "As odds apresentam volatilidade muito alta "
        "e elevado risco de alteração rápida."
    )


def analisar_volatilidade(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Executa o Volatility Engine.

    O score representa o nível de volatilidade:

    0   = máxima estabilidade
    100 = máxima volatilidade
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

    analises = [
        _analisar_item(
            item,
        )
        for item in snapshot
    ]

    scores = [
        _normalizar_numero(
            analise.get(
                "score",
            )
        )
        for analise in analises
    ]

    score_medio = (
        mean(
            scores,
        )
        if scores
        else 0.0
    )

    score_maximo = (
        max(
            scores,
        )
        if scores
        else 0.0
    )

    score_final = _limitar(
        score_medio * 0.75
        + score_maximo * 0.25,
    )

    maiores_variacoes = [
        _normalizar_numero(
            analise.get(
                "maior_variacao_absoluta",
            )
        )
        for analise in analises
    ]

    maior_variacao_global = (
        max(
            maiores_variacoes,
        )
        if maiores_variacoes
        else 0.0
    )

    amplitudes = [
        _normalizar_numero(
            analise.get(
                "amplitude_percentual",
            )
        )
        for analise in analises
    ]

    amplitude_media = (
        mean(
            amplitudes,
        )
        if amplitudes
        else 0.0
    )

    coeficientes = [
        _normalizar_numero(
            analise.get(
                "coeficiente_variacao",
            )
        )
        for analise in analises
    ]

    coeficiente_variacao_medio = (
        mean(
            coeficientes,
        )
        if coeficientes
        else 0.0
    )

    total_pontos_historicos = sum(
        _normalizar_inteiro(
            analise.get(
                "pontos_historicos",
            )
        )
        for analise in analises
    )

    total_mudancas = sum(
        _normalizar_inteiro(
            analise.get(
                "quantidade_mudancas",
            )
        )
        for analise in analises
    )

    itens_com_historico = sum(
        1
        for analise in analises
        if _normalizar_inteiro(
            analise.get(
                "pontos_historicos",
            )
        )
        >= 2
    )

    direcoes = {
        "subindo": 0,
        "caindo": 0,
        "estavel": 0,
        "indefinida": 0,
    }

    for analise in analises:
        direcao = _normalizar_texto(
            analise.get(
                "direcao",
            ),
            "INDEFINIDA",
        ).upper()

        if direcao in {
            "ALTA",
            "SUBINDO",
            "UP",
        }:
            direcoes["subindo"] += 1

        elif direcao in {
            "BAIXA",
            "CAINDO",
            "DOWN",
        }:
            direcoes["caindo"] += 1

        elif direcao in {
            "ESTAVEL",
            "ESTÁVEL",
            "STABLE",
        }:
            direcoes["estavel"] += 1

        else:
            direcoes["indefinida"] += 1

    classificacao = (
        _classificar_volatilidade(
            score_final,
        )
    )

    confidence = _obter_confianca(
        quantidade_itens=len(
            snapshot,
        ),
        pontos_historicos=(
            total_pontos_historicos
        ),
        itens_com_historico=(
            itens_com_historico
        ),
        quantidade_mudancas=(
            total_mudancas
        ),
    )

    volatility_factors = (
        _gerar_fatores_volatilidade(
            score=score_final,
            maior_variacao=(
                maior_variacao_global
            ),
            amplitude_media=(
                amplitude_media
            ),
            quantidade_mudancas=(
                total_mudancas
            ),
            direcoes=direcoes,
        )
    )

    stability_factors = (
        _gerar_fatores_estabilidade(
            score=score_final,
            maior_variacao=(
                maior_variacao_global
            ),
            amplitude_media=(
                amplitude_media
            ),
            quantidade_mudancas=(
                total_mudancas
            ),
            direcoes=direcoes,
        )
    )

    status = (
        STATUS_OK
        if snapshot
        else STATUS_DADOS_INSUFICIENTES
    )

    return {
        "engine": "VOLATILITY_ENGINE",
        "engine_version": (
            VOLATILITY_ENGINE_VERSION
        ),
        "status": status,
        "score": _arredondar(
            score_final,
        ),
        "classification": classificacao,
        "confidence": confidence,
        "summary": _gerar_resumo(
            classificacao,
        ),
        "metrics": {
            "quantidade_odds": len(
                snapshot,
            ),
            "itens_com_historico": (
                itens_com_historico
            ),
            "total_pontos_historicos": (
                total_pontos_historicos
            ),
            "total_mudancas": (
                total_mudancas
            ),
            "score_medio_odds": (
                _arredondar(
                    score_medio,
                )
            ),
            "score_maximo_odd": (
                _arredondar(
                    score_maximo,
                )
            ),
            "maior_variacao_percentual": (
                _arredondar(
                    maior_variacao_global,
                    4,
                )
            ),
            "amplitude_media_percentual": (
                _arredondar(
                    amplitude_media,
                    4,
                )
            ),
            "coeficiente_variacao_medio": (
                _arredondar(
                    coeficiente_variacao_medio,
                    4,
                )
            ),
            "tendencias_subindo": (
                direcoes["subindo"]
            ),
            "tendencias_caindo": (
                direcoes["caindo"]
            ),
            "tendencias_estaveis": (
                direcoes["estavel"]
            ),
            "tendencias_indefinidas": (
                direcoes["indefinida"]
            ),
        },
        "volatility_factors": (
            volatility_factors
        ),
        "stability_factors": (
            stability_factors
        ),
        "odds_analysis": [
            {
                "score": _arredondar(
                    analise["score"],
                ),
                "valor_atual": _arredondar(
                    analise["valor_atual"],
                    4,
                ),
                "pontos_historicos": (
                    analise[
                        "pontos_historicos"
                    ]
                ),
                "quantidade_mudancas": (
                    analise[
                        "quantidade_mudancas"
                    ]
                ),
                "media_variacao_absoluta": (
                    _arredondar(
                        analise[
                            "media_variacao_absoluta"
                        ],
                        4,
                    )
                ),
                "maior_variacao_absoluta": (
                    _arredondar(
                        analise[
                            "maior_variacao_absoluta"
                        ],
                        4,
                    )
                ),
                "amplitude_percentual": (
                    _arredondar(
                        analise[
                            "amplitude_percentual"
                        ],
                        4,
                    )
                ),
                "coeficiente_variacao": (
                    _arredondar(
                        analise[
                            "coeficiente_variacao"
                        ],
                        4,
                    )
                ),
                "direcao": (
                    analise["direcao"]
                ),
            }
            for analise in analises
        ],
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
        },
        "disclaimer": (
            "O Volatility Score é uma estimativa "
            "heurística baseada nos dados históricos "
            "e nas variações disponíveis. Ele não "
            "garante estabilidade futura das odds."
        ),
    }


def executar_volatility_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Nome público alternativo para uso pelo
    futuro Orchestrator.
    """

    return analisar_volatilidade(
        surebet,
    )


def obter_volatility_score(
    surebet: dict[str, Any],
) -> float:
    """
    Retorna apenas o score de volatilidade.
    """

    resultado = analisar_volatilidade(
        surebet,
    )

    return _normalizar_numero(
        resultado.get(
            "score",
        )
    )


def enriquecer_com_volatility_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Adiciona o resultado do Volatility Engine
    sem remover campos existentes.
    """

    resultado = analisar_volatilidade(
        surebet,
    )

    return {
        **surebet,
        "volatility_engine": resultado,
        "volatility_engine_score": (
            resultado["score"]
        ),
        "volatility_engine_classification": (
            resultado["classification"]
        ),
        "volatility_engine_confidence": (
            resultado["confidence"]
        ),
    }