from __future__ import annotations

import math
from statistics import mean, pstdev
from typing import Any


RISK_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = (
    "DADOS_INSUFICIENTES"
)

RISCO_MUITO_BAIXO = "MUITO_BAIXO"
RISCO_BAIXO = "BAIXO"
RISCO_MODERADO = "MODERADO"
RISCO_ALTO = "ALTO"
RISCO_MUITO_ALTO = "MUITO_ALTO"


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


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte representações comuns para booleano.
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
        }

    return bool(valor)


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


def _extrair_valor_odd(
    aposta: dict[str, Any],
) -> float:
    """
    Obtém o valor atual da odd.
    """

    return max(
        0.0,
        _normalizar_numero(
            aposta.get(
                "valor_atual",
                aposta.get(
                    "odd",
                    aposta.get(
                        "price",
                    ),
                ),
            )
        ),
    )


def _extrair_variacao_percentual(
    aposta: dict[str, Any],
) -> float:
    """
    Obtém uma variação percentual conhecida.
    """

    trend = _normalizar_objeto(
        aposta.get(
            "trend",
        )
    )

    intelligence = _normalizar_objeto(
        aposta.get(
            "trend_intelligence",
        )
    )

    previsao = _normalizar_objeto(
        aposta.get(
            "previsao",
        )
    )

    candidatos = [
        aposta.get(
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

    for valor in candidatos:
        if valor is not None:
            return _normalizar_numero(
                valor,
            )

    return 0.0


def _extrair_alerta(
    aposta: dict[str, Any],
) -> bool:
    """
    Verifica se uma odd possui alerta ativo.
    """

    intelligence = _normalizar_objeto(
        aposta.get(
            "trend_intelligence",
        )
    )

    return _normalizar_booleano(
        aposta.get(
            "alerta",
            intelligence.get(
                "alerta",
                False,
            ),
        )
    )


def _extrair_direcao(
    aposta: dict[str, Any],
) -> str:
    """
    Extrai a direção atual da odd.
    """

    trend = _normalizar_objeto(
        aposta.get(
            "trend",
        )
    )

    previsao = _normalizar_objeto(
        aposta.get(
            "previsao",
        )
    )

    return _normalizar_texto(
        trend.get(
            "direcao",
            previsao.get(
                "movimento_estimado",
                aposta.get(
                    "tendencia",
                ),
            ),
        ),
        "INDEFINIDA",
    ).upper()


def _extrair_confianca_previsao(
    aposta: dict[str, Any],
) -> float:
    """
    Extrai a confiança da previsão individual.
    """

    previsao = _normalizar_objeto(
        aposta.get(
            "previsao",
        )
    )

    return _limitar(
        _normalizar_numero(
            previsao.get(
                "confianca_percentual",
                aposta.get(
                    "confianca_percentual",
                ),
            )
        )
    )


def _obter_prediction_center(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o Prediction Center da oportunidade.
    """

    return _normalizar_objeto(
        surebet.get(
            "prediction_center",
        )
    )


def _obter_disappearance_probability(
    surebet: dict[str, Any],
) -> float:
    """
    Obtém a probabilidade estimada de desaparecimento.
    """

    prediction = _obter_prediction_center(
        surebet,
    )

    return _limitar(
        _normalizar_numero(
            surebet.get(
                "disappearance_probability",
                prediction.get(
                    "disappearance_probability",
                ),
            )
        )
    )


def _obter_survival_probability(
    surebet: dict[str, Any],
) -> float:
    """
    Obtém a probabilidade estimada de sobrevivência.
    """

    prediction = _obter_prediction_center(
        surebet,
    )

    valor = surebet.get(
        "survival_probability",
        prediction.get(
            "survival_probability",
        ),
    )

    if valor is not None:
        return _limitar(
            _normalizar_numero(
                valor,
            )
        )

    desaparecimento = (
        _obter_disappearance_probability(
            surebet,
        )
    )

    if desaparecimento > 0:
        return _limitar(
            100 - desaparecimento,
        )

    return 0.0


def _obter_volatilidade_textual(
    surebet: dict[str, Any],
) -> str:
    """
    Obtém a volatilidade textual disponível.
    """

    prediction = _obter_prediction_center(
        surebet,
    )

    indicadores = _normalizar_objeto(
        prediction.get(
            "indicadores",
        )
    )

    return _normalizar_texto(
        surebet.get(
            "volatilidade",
            indicadores.get(
                "volatilidade",
            ),
        ),
        "SEM_DADOS",
    ).upper()


def _calcular_volatilidade_snapshot(
    snapshot: list[dict[str, Any]],
) -> float:
    """
    Estima a volatilidade utilizando valores
    e variações presentes no snapshot.

    Retorna um índice entre 0 e 100.
    """

    variacoes = [
        abs(
            _extrair_variacao_percentual(
                aposta,
            )
        )
        for aposta in snapshot
    ]

    variacoes_validas = [
        valor
        for valor in variacoes
        if valor > 0
    ]

    valores_odds = [
        _extrair_valor_odd(
            aposta,
        )
        for aposta in snapshot
    ]

    valores_validos = [
        valor
        for valor in valores_odds
        if valor > 0
    ]

    score_variacoes = 0.0

    if variacoes_validas:
        media_variacoes = mean(
            variacoes_validas,
        )

        maior_variacao = max(
            variacoes_validas,
        )

        score_variacoes = _limitar(
            media_variacoes * 8
            + maior_variacao * 4,
        )

    score_dispersao = 0.0

    if len(
        valores_validos,
    ) >= 2:
        media_odds = mean(
            valores_validos,
        )

        if media_odds > 0:
            desvio = pstdev(
                valores_validos,
            )

            coeficiente_variacao = (
                desvio / media_odds
            ) * 100

            score_dispersao = _limitar(
                coeficiente_variacao * 5,
            )

    if (
        score_variacoes == 0
        and score_dispersao == 0
    ):
        return 0.0

    return _limitar(
        score_variacoes * 0.70
        + score_dispersao * 0.30,
    )


def _converter_volatilidade_textual(
    volatilidade: str,
) -> float:
    """
    Converte uma classificação textual em score.
    """

    mapa = {
        "MUITO_BAIXA": 8.0,
        "BAIXA": 20.0,
        "MEDIA": 50.0,
        "MÉDIA": 50.0,
        "MODERADA": 50.0,
        "ALTA": 78.0,
        "MUITO_ALTA": 95.0,
    }

    return mapa.get(
        volatilidade,
        0.0,
    )


def _calcular_score_alertas(
    snapshot: list[dict[str, Any]],
) -> tuple[float, int]:
    """
    Calcula o risco associado aos alertas ativos.

    Peso máximo: 20 pontos.
    """

    total = len(
        snapshot,
    )

    if total == 0:
        return (
            0.0,
            0,
        )

    quantidade_alertas = sum(
        1
        for aposta in snapshot
        if _extrair_alerta(
            aposta,
        )
    )

    proporcao = (
        quantidade_alertas
        / total
    )

    return (
        _limitar(
            proporcao * 20,
            0,
            20,
        ),
        quantidade_alertas,
    )


def _calcular_score_tendencias(
    snapshot: list[dict[str, Any]],
) -> tuple[
    float,
    dict[str, int],
]:
    """
    Calcula risco baseado nas direções das odds.

    Quedas e direções indefinidas elevam o risco.

    Peso máximo: 20 pontos.
    """

    contagem = {
        "subindo": 0,
        "caindo": 0,
        "estavel": 0,
        "indefinida": 0,
    }

    for aposta in snapshot:
        direcao = _extrair_direcao(
            aposta,
        )

        if direcao in {
            "ALTA",
            "SUBINDO",
            "UP",
        }:
            contagem["subindo"] += 1

        elif direcao in {
            "BAIXA",
            "CAINDO",
            "DOWN",
        }:
            contagem["caindo"] += 1

        elif direcao in {
            "ESTAVEL",
            "ESTÁVEL",
            "STABLE",
        }:
            contagem["estavel"] += 1

        else:
            contagem["indefinida"] += 1

    total = sum(
        contagem.values(),
    )

    if total == 0:
        return (
            0.0,
            contagem,
        )

    proporcao_caindo = (
        contagem["caindo"]
        / total
    )

    proporcao_indefinida = (
        contagem["indefinida"]
        / total
    )

    score = (
        proporcao_caindo * 15
        + proporcao_indefinida * 5
    )

    return (
        _limitar(
            score,
            0,
            20,
        ),
        contagem,
    )


def _calcular_score_confianca(
    snapshot: list[dict[str, Any]],
) -> tuple[float, float]:
    """
    Mede risco pela ausência de confiança nas
    previsões individuais.

    Peso máximo: 10 pontos.
    """

    confiancas = [
        _extrair_confianca_previsao(
            aposta,
        )
        for aposta in snapshot
    ]

    validas = [
        valor
        for valor in confiancas
        if valor > 0
    ]

    if not validas:
        return (
            5.0,
            0.0,
        )

    confianca_media = mean(
        validas,
    )

    risco = (
        100 - confianca_media
    ) / 100 * 10

    return (
        _limitar(
            risco,
            0,
            10,
        ),
        confianca_media,
    )


def _calcular_score_probabilidades(
    surebet: dict[str, Any],
) -> tuple[
    float,
    float,
    float,
]:
    """
    Calcula risco usando probabilidades de
    desaparecimento e sobrevivência.

    Peso máximo: 25 pontos.
    """

    desaparecimento = (
        _obter_disappearance_probability(
            surebet,
        )
    )

    sobrevivencia = (
        _obter_survival_probability(
            surebet,
        )
    )

    if (
        desaparecimento <= 0
        and sobrevivencia <= 0
    ):
        return (
            0.0,
            desaparecimento,
            sobrevivencia,
        )

    risco_desaparecimento = (
        desaparecimento
        / 100
    ) * 18

    risco_sobrevivencia = (
        (
            100 - sobrevivencia
        )
        / 100
    ) * 7

    return (
        _limitar(
            risco_desaparecimento
            + risco_sobrevivencia,
            0,
            25,
        ),
        desaparecimento,
        sobrevivencia,
    )


def _calcular_score_volatilidade(
    surebet: dict[str, Any],
    snapshot: list[dict[str, Any]],
) -> tuple[
    float,
    float,
    str,
]:
    """
    Calcula o componente de volatilidade.

    Peso máximo: 20 pontos.
    """

    volatilidade_textual = (
        _obter_volatilidade_textual(
            surebet,
        )
    )

    score_textual = (
        _converter_volatilidade_textual(
            volatilidade_textual,
        )
    )

    score_snapshot = (
        _calcular_volatilidade_snapshot(
            snapshot,
        )
    )

    if (
        score_textual > 0
        and score_snapshot > 0
    ):
        indice_volatilidade = (
            score_textual * 0.45
            + score_snapshot * 0.55
        )

    elif score_snapshot > 0:
        indice_volatilidade = (
            score_snapshot
        )

    else:
        indice_volatilidade = (
            score_textual
        )

    componente = (
        indice_volatilidade
        / 100
    ) * 20

    return (
        _limitar(
            componente,
            0,
            20,
        ),
        _limitar(
            indice_volatilidade,
        ),
        volatilidade_textual,
    )


def _calcular_penalidade_dados(
    surebet: dict[str, Any],
    snapshot: list[dict[str, Any]],
) -> tuple[float, list[str]]:
    """
    Adiciona risco quando faltam dados importantes.

    Peso máximo: 5 pontos.
    """

    faltantes: list[str] = []

    if not snapshot:
        faltantes.append(
            "snapshot",
        )

    if (
        _obter_disappearance_probability(
            surebet,
        )
        <= 0
        and _obter_survival_probability(
            surebet,
        )
        <= 0
    ):
        faltantes.append(
            "probabilidades_preditivas",
        )

    if (
        _obter_volatilidade_textual(
            surebet,
        )
        == "SEM_DADOS"
        and _calcular_volatilidade_snapshot(
            snapshot,
        )
        <= 0
    ):
        faltantes.append(
            "volatilidade",
        )

    score = min(
        5.0,
        len(
            faltantes,
        ) * 1.75,
    )

    return (
        score,
        faltantes,
    )


def _classificar_risco(
    score: float,
) -> str:
    """
    Classifica o risco pelo score final.
    """

    if score <= 15:
        return RISCO_MUITO_BAIXO

    if score <= 30:
        return RISCO_BAIXO

    if score <= 50:
        return RISCO_MODERADO

    if score <= 70:
        return RISCO_ALTO

    return RISCO_MUITO_ALTO


def _obter_confianca_analise(
    *,
    snapshot: list[dict[str, Any]],
    probabilidades_disponiveis: bool,
    volatilidade_disponivel: bool,
    confianca_media: float,
) -> str:
    """
    Mede a confiança do próprio Risk Engine.
    """

    pontos = 0

    if snapshot:
        pontos += 30

    if len(
        snapshot,
    ) >= 2:
        pontos += 20

    if probabilidades_disponiveis:
        pontos += 25

    if volatilidade_disponivel:
        pontos += 15

    if confianca_media > 0:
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


def _gerar_fatores_risco(
    *,
    risk_score: float,
    disappearance_probability: float,
    survival_probability: float,
    volatility_index: float,
    odds_em_alerta: int,
    tendencias: dict[str, int],
    missing_fields: list[str],
) -> list[str]:
    """
    Gera fatores que aumentam o risco.
    """

    fatores: list[str] = []

    if disappearance_probability >= 35:
        fatores.append(
            "Probabilidade de desaparecimento elevada."
        )
    elif disappearance_probability >= 18:
        fatores.append(
            "Probabilidade de desaparecimento "
            "em nível moderado."
        )

    if (
        survival_probability > 0
        and survival_probability < 55
    ):
        fatores.append(
            "Probabilidade de sobrevivência baixa."
        )

    if volatility_index >= 70:
        fatores.append(
            "As odds apresentam volatilidade elevada."
        )
    elif volatility_index >= 45:
        fatores.append(
            "As odds apresentam volatilidade moderada."
        )

    if odds_em_alerta >= 2:
        fatores.append(
            "Múltiplas odds possuem alertas ativos."
        )
    elif odds_em_alerta == 1:
        fatores.append(
            "Existe uma odd com alerta ativo."
        )

    if tendencias["caindo"] > 0:
        fatores.append(
            "Há odds com tendência de queda."
        )

    if tendencias["indefinida"] > 0:
        fatores.append(
            "Parte das tendências ainda está "
            "indefinida."
        )

    if missing_fields:
        fatores.append(
            "A análise possui dados incompletos: "
            + ", ".join(
                missing_fields,
            )
            + "."
        )

    if (
        risk_score >= 70
        and not fatores
    ):
        fatores.append(
            "A combinação dos indicadores produz "
            "risco muito elevado."
        )

    return fatores


def _gerar_fatores_protecao(
    *,
    survival_probability: float,
    disappearance_probability: float,
    volatility_index: float,
    odds_em_alerta: int,
    tendencias: dict[str, int],
    confidence_average: float,
) -> list[str]:
    """
    Gera fatores que reduzem o risco.
    """

    fatores: list[str] = []

    if survival_probability >= 80:
        fatores.append(
            "Probabilidade de sobrevivência elevada."
        )

    if (
        disappearance_probability > 0
        and disappearance_probability <= 12
    ):
        fatores.append(
            "Probabilidade de desaparecimento baixa."
        )

    if volatility_index <= 20:
        fatores.append(
            "As odds apresentam baixa volatilidade."
        )

    if odds_em_alerta == 0:
        fatores.append(
            "Nenhuma odd possui alerta ativo."
        )

    total_tendencias = sum(
        tendencias.values(),
    )

    if (
        total_tendencias > 0
        and tendencias["caindo"] == 0
    ):
        fatores.append(
            "Não existem odds com tendência de queda."
        )

    if confidence_average >= 75:
        fatores.append(
            "As previsões individuais possuem "
            "boa confiança média."
        )

    return fatores


def _gerar_resumo(
    *,
    classificacao: str,
    risk_score: float,
) -> str:
    """
    Gera um resumo legível da análise.
    """

    if classificacao == RISCO_MUITO_BAIXO:
        return (
            "A oportunidade apresenta risco muito "
            "baixo nos indicadores disponíveis."
        )

    if classificacao == RISCO_BAIXO:
        return (
            "A oportunidade apresenta risco baixo, "
            "mas ainda deve ser monitorada."
        )

    if classificacao == RISCO_MODERADO:
        return (
            "A oportunidade apresenta risco moderado. "
            "Recomenda-se avaliar os demais motores "
            "antes de agir."
        )

    if classificacao == RISCO_ALTO:
        return (
            "A oportunidade apresenta risco alto e "
            "exige atenção antes da execução."
        )

    return (
        "A oportunidade apresenta risco muito alto. "
        f"Risk Score atual: {risk_score:.2f}."
    )


def _obter_status(
    *,
    snapshot: list[dict[str, Any]],
    disappearance_probability: float,
    survival_probability: float,
    volatility_index: float,
) -> str:
    """
    Define se existem dados mínimos para análise.
    """

    possui_predicao = (
        disappearance_probability > 0
        or survival_probability > 0
    )

    possui_volatilidade = (
        volatility_index > 0
    )

    if (
        snapshot
        or possui_predicao
        or possui_volatilidade
    ):
        return STATUS_OK

    return STATUS_DADOS_INSUFICIENTES


def analisar_risco(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Executa o Risk Engine.

    O score representa o nível de risco:

    0   = menor risco
    100 = maior risco

    O motor utiliza somente os dados presentes
    na surebet e não consulta banco, APIs ou
    outras engines.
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

    (
        score_probabilidades,
        disappearance_probability,
        survival_probability,
    ) = _calcular_score_probabilidades(
        surebet,
    )

    (
        score_volatilidade,
        volatility_index,
        volatility_label,
    ) = _calcular_score_volatilidade(
        surebet,
        snapshot,
    )

    (
        score_alertas,
        odds_em_alerta,
    ) = _calcular_score_alertas(
        snapshot,
    )

    (
        score_tendencias,
        tendencias,
    ) = _calcular_score_tendencias(
        snapshot,
    )

    (
        score_confianca,
        confidence_average,
    ) = _calcular_score_confianca(
        snapshot,
    )

    (
        penalidade_dados,
        missing_fields,
    ) = _calcular_penalidade_dados(
        surebet,
        snapshot,
    )

    risk_score = _limitar(
        score_probabilidades
        + score_volatilidade
        + score_alertas
        + score_tendencias
        + score_confianca
        + penalidade_dados,
    )

    classificacao = _classificar_risco(
        risk_score,
    )

    probabilidades_disponiveis = (
        disappearance_probability > 0
        or survival_probability > 0
    )

    volatilidade_disponivel = (
        volatility_index > 0
    )

    confidence = _obter_confianca_analise(
        snapshot=snapshot,
        probabilidades_disponiveis=(
            probabilidades_disponiveis
        ),
        volatilidade_disponivel=(
            volatilidade_disponivel
        ),
        confianca_media=(
            confidence_average
        ),
    )

    risk_factors = _gerar_fatores_risco(
        risk_score=risk_score,
        disappearance_probability=(
            disappearance_probability
        ),
        survival_probability=(
            survival_probability
        ),
        volatility_index=(
            volatility_index
        ),
        odds_em_alerta=(
            odds_em_alerta
        ),
        tendencias=tendencias,
        missing_fields=(
            missing_fields
        ),
    )

    protective_factors = (
        _gerar_fatores_protecao(
            survival_probability=(
                survival_probability
            ),
            disappearance_probability=(
                disappearance_probability
            ),
            volatility_index=(
                volatility_index
            ),
            odds_em_alerta=(
                odds_em_alerta
            ),
            tendencias=tendencias,
            confidence_average=(
                confidence_average
            ),
        )
    )

    status = _obter_status(
        snapshot=snapshot,
        disappearance_probability=(
            disappearance_probability
        ),
        survival_probability=(
            survival_probability
        ),
        volatility_index=(
            volatility_index
        ),
    )

    summary = _gerar_resumo(
        classificacao=classificacao,
        risk_score=risk_score,
    )

    return {
        "engine": "RISK_ENGINE",
        "engine_version": (
            RISK_ENGINE_VERSION
        ),
        "status": status,
        "score": _arredondar(
            risk_score,
        ),
        "classification": classificacao,
        "confidence": confidence,
        "summary": summary,
        "metrics": {
            "disappearance_probability": (
                _arredondar(
                    disappearance_probability,
                )
            ),
            "survival_probability": (
                _arredondar(
                    survival_probability,
                )
            ),
            "volatility_index": (
                _arredondar(
                    volatility_index,
                )
            ),
            "volatility_label": (
                volatility_label
            ),
            "odds_em_alerta": (
                odds_em_alerta
            ),
            "quantidade_odds": len(
                snapshot,
            ),
            "confianca_media_previsoes": (
                _arredondar(
                    confidence_average,
                )
            ),
            "tendencias_subindo": (
                tendencias["subindo"]
            ),
            "tendencias_caindo": (
                tendencias["caindo"]
            ),
            "tendencias_estaveis": (
                tendencias["estavel"]
            ),
            "tendencias_indefinidas": (
                tendencias["indefinida"]
            ),
        },
        "components": {
            "probabilidades": {
                "score": _arredondar(
                    score_probabilidades,
                ),
                "peso_maximo": 25.0,
            },
            "volatilidade": {
                "score": _arredondar(
                    score_volatilidade,
                ),
                "peso_maximo": 20.0,
            },
            "alertas": {
                "score": _arredondar(
                    score_alertas,
                ),
                "peso_maximo": 20.0,
            },
            "tendencias": {
                "score": _arredondar(
                    score_tendencias,
                ),
                "peso_maximo": 20.0,
            },
            "confianca_previsoes": {
                "score": _arredondar(
                    score_confianca,
                ),
                "peso_maximo": 10.0,
            },
            "qualidade_dados": {
                "score": _arredondar(
                    penalidade_dados,
                ),
                "peso_maximo": 5.0,
            },
        },
        "risk_factors": risk_factors,
        "protective_factors": (
            protective_factors
        ),
        "missing_fields": missing_fields,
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
            "O Risk Score é uma avaliação "
            "heurística baseada nos indicadores "
            "disponíveis. Ele não garante que a "
            "oportunidade permanecerá ativa nem "
            "elimina riscos operacionais das casas."
        ),
    }


def executar_risk_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Nome público alternativo para uso pelo
    futuro Orchestrator.
    """

    return analisar_risco(
        surebet,
    )


def obter_risk_score(
    surebet: dict[str, Any],
) -> float:
    """
    Retorna somente o score numérico de risco.
    """

    resultado = analisar_risco(
        surebet,
    )

    return _normalizar_numero(
        resultado.get(
            "score",
        )
    )


def enriquecer_com_risk_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Adiciona o resultado do Risk Engine sem
    remover os campos existentes.
    """

    resultado = analisar_risco(
        surebet,
    )

    return {
        **surebet,
        "risk_engine": resultado,
        "risk_engine_score": (
            resultado["score"]
        ),
        "risk_engine_classification": (
            resultado["classification"]
        ),
        "risk_engine_confidence": (
            resultado["confidence"]
        ),
    }