from __future__ import annotations

import math
from statistics import mean
from typing import Any


TREND_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"

TENDENCIA_FORTE_ALTA = "FORTE_ALTA"
TENDENCIA_ALTA = "ALTA"
TENDENCIA_ESTAVEL = "ESTAVEL"
TENDENCIA_BAIXA = "BAIXA"
TENDENCIA_FORTE_BAIXA = "FORTE_BAIXA"
TENDENCIA_INDEFINIDA = "INDEFINIDA"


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
    Retorna somente listas válidas.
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
    Retorna somente dicionários válidos.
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
    Normaliza e arredonda um valor.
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
    Extrai apenas apostas válidas.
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


def _extrair_historico(
    item: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extrai o histórico disponível de uma odd.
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


def _extrair_valor(
    registro: dict[str, Any],
) -> float:
    """
    Extrai um valor de odd.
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
        if candidato is None:
            continue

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

    return _extrair_valor(
        item,
    )


def _extrair_direcao_informada(
    item: dict[str, Any],
) -> str:
    """
    Extrai a direção já calculada por outros módulos.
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


def _extrair_forca_informada(
    item: dict[str, Any],
) -> float:
    """
    Extrai uma força de tendência já calculada.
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
        trend.get(
            "forca",
        ),
        trend.get(
            "score",
        ),
        intelligence.get(
            "score",
        ),
        item.get(
            "trend_score",
        ),
    ]

    for candidato in candidatos:
        if candidato is not None:
            return _limitar(
                _normalizar_numero(
                    candidato,
                )
            )

    return 0.0


def _extrair_variacao_informada(
    item: dict[str, Any],
) -> float:
    """
    Extrai uma variação percentual já disponível.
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


def _calcular_variacoes(
    valores: list[float],
) -> list[float]:
    """
    Calcula variações percentuais consecutivas.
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


def _calcular_inclinacao_percentual(
    valores: list[float],
) -> float:
    """
    Calcula a variação percentual entre o primeiro
    e o último ponto.
    """

    if len(
        valores,
    ) < 2:
        return 0.0

    primeiro = valores[0]
    ultimo = valores[-1]

    if primeiro <= 0:
        return 0.0

    return (
        (
            ultimo
            - primeiro
        )
        / primeiro
    ) * 100


def _calcular_consistencia(
    variacoes: list[float],
    direcao: str,
) -> float:
    """
    Mede quantas mudanças confirmam a direção.
    """

    if not variacoes:
        return 0.0

    if direcao in {
        "ALTA",
        "FORTE_ALTA",
    }:
        coerentes = sum(
            1
            for variacao in variacoes
            if variacao > 0
        )

    elif direcao in {
        "BAIXA",
        "FORTE_BAIXA",
    }:
        coerentes = sum(
            1
            for variacao in variacoes
            if variacao < 0
        )

    else:
        coerentes = sum(
            1
            for variacao in variacoes
            if abs(
                variacao,
            )
            <= 0.10
        )

    return (
        coerentes
        / len(
            variacoes,
        )
    ) * 100


def _normalizar_direcao(
    direcao: str,
) -> str:
    """
    Converte diferentes nomes para o padrão interno.
    """

    valor = _normalizar_texto(
        direcao,
        "INDEFINIDA",
    ).upper()

    if valor in {
        "FORTE_ALTA",
        "ALTA_FORTE",
    }:
        return TENDENCIA_FORTE_ALTA

    if valor in {
        "ALTA",
        "SUBINDO",
        "UP",
    }:
        return TENDENCIA_ALTA

    if valor in {
        "FORTE_BAIXA",
        "BAIXA_FORTE",
    }:
        return TENDENCIA_FORTE_BAIXA

    if valor in {
        "BAIXA",
        "CAINDO",
        "DOWN",
    }:
        return TENDENCIA_BAIXA

    if valor in {
        "ESTAVEL",
        "ESTÁVEL",
        "STABLE",
    }:
        return TENDENCIA_ESTAVEL

    return TENDENCIA_INDEFINIDA


def _classificar_por_inclinacao(
    inclinacao: float,
) -> str:
    """
    Classifica a direção com base na inclinação.
    """

    if inclinacao >= 2.0:
        return TENDENCIA_FORTE_ALTA

    if inclinacao >= 0.15:
        return TENDENCIA_ALTA

    if inclinacao <= -2.0:
        return TENDENCIA_FORTE_BAIXA

    if inclinacao <= -0.15:
        return TENDENCIA_BAIXA

    return TENDENCIA_ESTAVEL


def _calcular_forca(
    *,
    inclinacao: float,
    variacao_media: float,
    consistencia: float,
    quantidade_mudancas: int,
    forca_informada: float,
) -> float:
    """
    Calcula a força da tendência entre 0 e 100.
    """

    score_inclinacao = _limitar(
        abs(
            inclinacao,
        )
        * 15,
    )

    score_movimento = _limitar(
        abs(
            variacao_media,
        )
        * 20,
    )

    score_consistencia = _limitar(
        consistencia,
    )

    score_frequencia = _limitar(
        quantidade_mudancas
        * 10,
    )

    componentes = [
        score_inclinacao * 0.35,
        score_movimento * 0.20,
        score_consistencia * 0.30,
        score_frequencia * 0.15,
    ]

    score_calculado = sum(
        componentes,
    )

    if forca_informada > 0:
        return _limitar(
            score_calculado * 0.70
            + forca_informada * 0.30,
        )

    return _limitar(
        score_calculado,
    )


def _analisar_item(
    item: dict[str, Any],
) -> dict[str, Any]:
    """
    Analisa a tendência de uma odd individual.
    """

    historico = _extrair_historico(
        item,
    )

    valores = [
        _extrair_valor(
            registro,
        )
        for registro in historico
    ]

    valores = [
        valor
        for valor in valores
        if valor > 0
    ]

    valor_atual = _extrair_valor_atual(
        item,
    )

    if (
        valor_atual > 0
        and (
            not valores
            or valores[-1]
            != valor_atual
        )
    ):
        valores.append(
            valor_atual,
        )

    variacoes = _calcular_variacoes(
        valores,
    )

    variacao_informada = (
        _extrair_variacao_informada(
            item,
        )
    )

    if (
        not variacoes
        and variacao_informada != 0
    ):
        variacoes = [
            variacao_informada,
        ]

    inclinacao = (
        _calcular_inclinacao_percentual(
            valores,
        )
    )

    if (
        inclinacao == 0
        and variacao_informada != 0
    ):
        inclinacao = variacao_informada

    direcao_calculada = (
        _classificar_por_inclinacao(
            inclinacao,
        )
    )

    direcao_informada = (
        _normalizar_direcao(
            _extrair_direcao_informada(
                item,
            )
        )
    )

    if (
        direcao_informada
        != TENDENCIA_INDEFINIDA
        and len(
            valores,
        )
        < 2
    ):
        direcao_final = direcao_informada
    else:
        direcao_final = direcao_calculada

    variacao_media = (
        mean(
            variacoes,
        )
        if variacoes
        else 0.0
    )

    consistencia = _calcular_consistencia(
        variacoes,
        direcao_final,
    )

    quantidade_mudancas = max(
        _normalizar_inteiro(
            item.get(
                "quantidade_mudancas",
            )
        ),
        len(
            variacoes,
        ),
    )

    forca = _calcular_forca(
        inclinacao=inclinacao,
        variacao_media=variacao_media,
        consistencia=consistencia,
        quantidade_mudancas=(
            quantidade_mudancas
        ),
        forca_informada=(
            _extrair_forca_informada(
                item,
            )
        ),
    )

    return {
        "direcao": direcao_final,
        "forca": forca,
        "valor_atual": valor_atual,
        "pontos_historicos": len(
            valores,
        ),
        "quantidade_mudancas": (
            quantidade_mudancas
        ),
        "inclinacao_percentual": (
            inclinacao
        ),
        "variacao_media_percentual": (
            variacao_media
        ),
        "consistencia_percentual": (
            consistencia
        ),
    }


def _calcular_score_direcional(
    direcao: str,
    forca: float,
) -> float:
    """
    Converte direção e força em score direcional.

    -100 = forte baixa
      0 = estabilidade
    +100 = forte alta
    """

    if direcao == TENDENCIA_FORTE_ALTA:
        return forca

    if direcao == TENDENCIA_ALTA:
        return forca * 0.75

    if direcao == TENDENCIA_FORTE_BAIXA:
        return -forca

    if direcao == TENDENCIA_BAIXA:
        return -forca * 0.75

    return 0.0


def _classificar_tendencia_global(
    score_direcional: float,
) -> str:
    """
    Classifica a tendência consolidada.
    """

    if score_direcional >= 65:
        return TENDENCIA_FORTE_ALTA

    if score_direcional >= 20:
        return TENDENCIA_ALTA

    if score_direcional <= -65:
        return TENDENCIA_FORTE_BAIXA

    if score_direcional <= -20:
        return TENDENCIA_BAIXA

    return TENDENCIA_ESTAVEL


def _calcular_consenso_direcional(
    analises: list[dict[str, Any]],
    tendencia_global: str,
) -> float:
    """
    Mede quantas odds concordam com a direção global.
    """

    if not analises:
        return 0.0

    if tendencia_global in {
        TENDENCIA_FORTE_ALTA,
        TENDENCIA_ALTA,
    }:
        coerentes = sum(
            1
            for analise in analises
            if analise.get(
                "direcao",
            )
            in {
                TENDENCIA_FORTE_ALTA,
                TENDENCIA_ALTA,
            }
        )

    elif tendencia_global in {
        TENDENCIA_FORTE_BAIXA,
        TENDENCIA_BAIXA,
    }:
        coerentes = sum(
            1
            for analise in analises
            if analise.get(
                "direcao",
            )
            in {
                TENDENCIA_FORTE_BAIXA,
                TENDENCIA_BAIXA,
            }
        )

    else:
        coerentes = sum(
            1
            for analise in analises
            if analise.get(
                "direcao",
            )
            == TENDENCIA_ESTAVEL
        )

    return (
        coerentes
        / len(
            analises,
        )
    ) * 100


def _obter_confianca(
    *,
    quantidade_odds: int,
    total_pontos_historicos: int,
    total_mudancas: int,
    consenso_direcional: float,
) -> str:
    """
    Mede a confiança da análise consolidada.
    """

    pontos = 0

    if quantidade_odds > 0:
        pontos += 20

    if quantidade_odds >= 3:
        pontos += 20
    elif quantidade_odds >= 2:
        pontos += 10

    if total_pontos_historicos >= 9:
        pontos += 25
    elif total_pontos_historicos >= 4:
        pontos += 15

    if total_mudancas >= 6:
        pontos += 20
    elif total_mudancas >= 2:
        pontos += 10

    if consenso_direcional >= 75:
        pontos += 15
    elif consenso_direcional >= 50:
        pontos += 8

    if pontos >= 85:
        return "MUITO_ALTA"

    if pontos >= 65:
        return "ALTA"

    if pontos >= 45:
        return "MEDIA"

    if pontos >= 25:
        return "BAIXA"

    return "MUITO_BAIXA"


def _gerar_fatores_tendencia(
    *,
    tendencia: str,
    forca_media: float,
    consenso_direcional: float,
    contagem: dict[str, int],
) -> list[str]:
    """
    Gera fatores que sustentam a tendência.
    """

    fatores: list[str] = []

    if tendencia == TENDENCIA_FORTE_ALTA:
        fatores.append(
            "As odds apresentam forte movimento "
            "de alta."
        )

    elif tendencia == TENDENCIA_ALTA:
        fatores.append(
            "As odds apresentam tendência positiva."
        )

    elif tendencia == TENDENCIA_FORTE_BAIXA:
        fatores.append(
            "As odds apresentam forte movimento "
            "de queda."
        )

    elif tendencia == TENDENCIA_BAIXA:
        fatores.append(
            "As odds apresentam tendência negativa."
        )

    else:
        fatores.append(
            "O comportamento consolidado indica "
            "estabilidade."
        )

    if forca_media >= 70:
        fatores.append(
            "A força média da tendência está elevada."
        )
    elif forca_media >= 40:
        fatores.append(
            "A força média da tendência é moderada."
        )

    if consenso_direcional >= 75:
        fatores.append(
            "A maioria das odds confirma a mesma "
            "direção."
        )

    if contagem["subindo"] > contagem["caindo"]:
        fatores.append(
            "Existem mais odds subindo do que caindo."
        )

    if contagem["caindo"] > contagem["subindo"]:
        fatores.append(
            "Existem mais odds caindo do que subindo."
        )

    return fatores


def _gerar_fatores_atencao(
    *,
    consenso_direcional: float,
    contagem: dict[str, int],
    total_pontos_historicos: int,
) -> list[str]:
    """
    Gera fatores que reduzem a confiabilidade.
    """

    fatores: list[str] = []

    if consenso_direcional < 50:
        fatores.append(
            "As odds não apresentam direção "
            "predominante."
        )

    if (
        contagem["subindo"] > 0
        and contagem["caindo"] > 0
    ):
        fatores.append(
            "Existem movimentos em direções opostas."
        )

    if contagem["indefinida"] > 0:
        fatores.append(
            "Parte das odds possui tendência "
            "indefinida."
        )

    if total_pontos_historicos < 4:
        fatores.append(
            "O histórico ainda é pequeno para uma "
            "conclusão mais confiável."
        )

    return fatores


def _gerar_resumo(
    tendencia: str,
) -> str:
    """
    Gera um resumo legível.
    """

    if tendencia == TENDENCIA_FORTE_ALTA:
        return (
            "O mercado apresenta forte tendência "
            "de alta nas odds analisadas."
        )

    if tendencia == TENDENCIA_ALTA:
        return (
            "O mercado apresenta tendência de alta."
        )

    if tendencia == TENDENCIA_FORTE_BAIXA:
        return (
            "O mercado apresenta forte tendência "
            "de queda."
        )

    if tendencia == TENDENCIA_BAIXA:
        return (
            "O mercado apresenta tendência de queda."
        )

    return (
        "O mercado apresenta comportamento "
        "predominantemente estável."
    )


def analisar_tendencia(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Executa o Trend Engine.

    O motor consolida direção, força, consistência
    e consenso das odds analisadas.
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

    scores_direcionais = [
        _calcular_score_direcional(
            _normalizar_texto(
                analise.get(
                    "direcao",
                ),
                TENDENCIA_INDEFINIDA,
            ),
            _normalizar_numero(
                analise.get(
                    "forca",
                )
            ),
        )
        for analise in analises
    ]

    score_direcional = (
        mean(
            scores_direcionais,
        )
        if scores_direcionais
        else 0.0
    )

    tendencia_global = (
        _classificar_tendencia_global(
            score_direcional,
        )
    )

    forcas = [
        _normalizar_numero(
            analise.get(
                "forca",
            )
        )
        for analise in analises
    ]

    forca_media = (
        mean(
            forcas,
        )
        if forcas
        else 0.0
    )

    consistencias = [
        _normalizar_numero(
            analise.get(
                "consistencia_percentual",
            )
        )
        for analise in analises
    ]

    consistencia_media = (
        mean(
            consistencias,
        )
        if consistencias
        else 0.0
    )

    contagem = {
        "subindo": 0,
        "caindo": 0,
        "estavel": 0,
        "indefinida": 0,
    }

    for analise in analises:
        direcao = analise.get(
            "direcao",
        )

        if direcao in {
            TENDENCIA_FORTE_ALTA,
            TENDENCIA_ALTA,
        }:
            contagem["subindo"] += 1

        elif direcao in {
            TENDENCIA_FORTE_BAIXA,
            TENDENCIA_BAIXA,
        }:
            contagem["caindo"] += 1

        elif direcao == TENDENCIA_ESTAVEL:
            contagem["estavel"] += 1

        else:
            contagem["indefinida"] += 1

    consenso_direcional = (
        _calcular_consenso_direcional(
            analises,
            tendencia_global,
        )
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

    confidence = _obter_confianca(
        quantidade_odds=len(
            snapshot,
        ),
        total_pontos_historicos=(
            total_pontos_historicos
        ),
        total_mudancas=(
            total_mudancas
        ),
        consenso_direcional=(
            consenso_direcional
        ),
    )

    trend_factors = (
        _gerar_fatores_tendencia(
            tendencia=tendencia_global,
            forca_media=forca_media,
            consenso_direcional=(
                consenso_direcional
            ),
            contagem=contagem,
        )
    )

    attention_factors = (
        _gerar_fatores_atencao(
            consenso_direcional=(
                consenso_direcional
            ),
            contagem=contagem,
            total_pontos_historicos=(
                total_pontos_historicos
            ),
        )
    )

    status = (
        STATUS_OK
        if snapshot
        else STATUS_DADOS_INSUFICIENTES
    )

    return {
        "engine": "TREND_ENGINE",
        "engine_version": (
            TREND_ENGINE_VERSION
        ),
        "status": status,
        "score": _arredondar(
            abs(
                score_direcional,
            )
        ),
        "directional_score": (
            _arredondar(
                score_direcional,
            )
        ),
        "classification": (
            tendencia_global
        ),
        "confidence": confidence,
        "summary": _gerar_resumo(
            tendencia_global,
        ),
        "metrics": {
            "quantidade_odds": len(
                snapshot,
            ),
            "total_pontos_historicos": (
                total_pontos_historicos
            ),
            "total_mudancas": (
                total_mudancas
            ),
            "forca_media": _arredondar(
                forca_media,
            ),
            "consistencia_media": (
                _arredondar(
                    consistencia_media,
                )
            ),
            "consenso_direcional": (
                _arredondar(
                    consenso_direcional,
                )
            ),
            "tendencias_subindo": (
                contagem["subindo"]
            ),
            "tendencias_caindo": (
                contagem["caindo"]
            ),
            "tendencias_estaveis": (
                contagem["estavel"]
            ),
            "tendencias_indefinidas": (
                contagem["indefinida"]
            ),
        },
        "trend_factors": (
            trend_factors
        ),
        "attention_factors": (
            attention_factors
        ),
        "odds_analysis": [
            {
                "direction": (
                    analise["direcao"]
                ),
                "strength": _arredondar(
                    analise["forca"],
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
                "inclinacao_percentual": (
                    _arredondar(
                        analise[
                            "inclinacao_percentual"
                        ],
                        4,
                    )
                ),
                "variacao_media_percentual": (
                    _arredondar(
                        analise[
                            "variacao_media_percentual"
                        ],
                        4,
                    )
                ),
                "consistencia_percentual": (
                    _arredondar(
                        analise[
                            "consistencia_percentual"
                        ],
                        2,
                    )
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
            "O Trend Score representa uma análise "
            "heurística da direção e da força dos "
            "movimentos recentes das odds. Ele não "
            "garante que a tendência continuará."
        ),
    }


def executar_trend_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Nome público alternativo para o Orchestrator.
    """

    return analisar_tendencia(
        surebet,
    )


def obter_trend_score(
    surebet: dict[str, Any],
) -> float:
    """
    Retorna apenas a intensidade da tendência.
    """

    resultado = analisar_tendencia(
        surebet,
    )

    return _normalizar_numero(
        resultado.get(
            "score",
        )
    )


def enriquecer_com_trend_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Adiciona o resultado do Trend Engine sem
    remover campos existentes.
    """

    resultado = analisar_tendencia(
        surebet,
    )

    return {
        **surebet,
        "trend_engine": resultado,
        "trend_engine_score": (
            resultado["score"]
        ),
        "trend_engine_directional_score": (
            resultado[
                "directional_score"
            ]
        ),
        "trend_engine_classification": (
            resultado["classification"]
        ),
        "trend_engine_confidence": (
            resultado["confidence"]
        ),
    }