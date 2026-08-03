from __future__ import annotations

import math
from statistics import mean, median, pstdev
from typing import Any


CONSENSUS_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"

CONSENSO_MUITO_BAIXO = "MUITO_BAIXO"
CONSENSO_BAIXO = "BAIXO"
CONSENSO_MODERADO = "MODERADO"
CONSENSO_ALTO = "ALTO"
CONSENSO_MUITO_ALTO = "MUITO_ALTO"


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
    Extrai somente apostas válidas.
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


def _extrair_casa(
    aposta: dict[str, Any],
) -> str:
    """
    Extrai o nome da casa.
    """

    return _normalizar_texto(
        aposta.get(
            "casa",
            aposta.get(
                "bookmaker",
                aposta.get(
                    "bookmaker_nome",
                ),
            ),
        ),
        "CASA_DESCONHECIDA",
    )


def _extrair_resultado(
    aposta: dict[str, Any],
) -> str:
    """
    Extrai o resultado ou seleção da aposta.
    """

    return _normalizar_texto(
        aposta.get(
            "resultado",
            aposta.get(
                "outcome",
                aposta.get(
                    "selecao",
                ),
            ),
        ),
        "RESULTADO_DESCONHECIDO",
    )


def _extrair_odd(
    aposta: dict[str, Any],
) -> float:
    """
    Extrai o valor atual da odd.
    """

    candidatos = [
        aposta.get(
            "valor_atual",
        ),
        aposta.get(
            "odd",
        ),
        aposta.get(
            "price",
        ),
    ]

    for candidato in candidatos:
        if candidato is None:
            continue

        valor = _normalizar_numero(
            candidato,
        )

        if valor > 1:
            return valor

    return 0.0


def _agrupar_por_resultado(
    snapshot: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """
    Agrupa as odds por resultado.

    O consenso deve ser medido entre casas que
    precificam o mesmo resultado.
    """

    grupos: dict[
        str,
        list[dict[str, Any]],
    ] = {}

    for aposta in snapshot:
        resultado = _extrair_resultado(
            aposta,
        )

        odd = _extrair_odd(
            aposta,
        )

        if odd <= 1:
            continue

        grupos.setdefault(
            resultado,
            [],
        ).append(
            {
                "casa": _extrair_casa(
                    aposta,
                ),
                "resultado": resultado,
                "odd": odd,
            }
        )

    return grupos


def _calcular_coeficiente_variacao(
    valores: list[float],
) -> float:
    """
    Calcula a dispersão relativa das odds.
    """

    if len(
        valores,
    ) < 2:
        return 0.0

    media_valores = mean(
        valores,
    )

    if media_valores <= 0:
        return 0.0

    return (
        pstdev(
            valores,
        )
        / media_valores
    ) * 100


def _calcular_amplitude_percentual(
    valores: list[float],
) -> float:
    """
    Calcula a amplitude relativa do grupo.
    """

    if len(
        valores,
    ) < 2:
        return 0.0

    media_valores = mean(
        valores,
    )

    if media_valores <= 0:
        return 0.0

    return (
        (
            max(
                valores,
            )
            - min(
                valores,
            )
        )
        / media_valores
    ) * 100


def _calcular_desvio_mediano_percentual(
    valor: float,
    mediana: float,
) -> float:
    """
    Calcula a distância percentual até a mediana.
    """

    if mediana <= 0:
        return 0.0

    return abs(
        (
            valor
            - mediana
        )
        / mediana
    ) * 100


def _detectar_outliers(
    apostas: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Detecta odds afastadas da mediana.

    Para grupos pequenos, usa limite percentual
    adaptativo em vez de depender apenas de desvio
    padrão.
    """

    valores = [
        _normalizar_numero(
            aposta.get(
                "odd",
            )
        )
        for aposta in apostas
    ]

    valores = [
        valor
        for valor in valores
        if valor > 1
    ]

    if len(
        valores,
    ) < 3:
        return []

    mediana_valores = median(
        valores,
    )

    coeficiente_variacao = (
        _calcular_coeficiente_variacao(
            valores,
        )
    )

    limite_percentual = max(
        2.5,
        coeficiente_variacao * 2.5,
    )

    limite_percentual = min(
        limite_percentual,
        12.0,
    )

    outliers: list[
        dict[str, Any]
    ] = []

    for aposta in apostas:
        odd = _normalizar_numero(
            aposta.get(
                "odd",
            )
        )

        desvio_percentual = (
            _calcular_desvio_mediano_percentual(
                odd,
                mediana_valores,
            )
        )

        if (
            desvio_percentual
            > limite_percentual
        ):
            outliers.append(
                {
                    "casa": aposta.get(
                        "casa",
                    ),
                    "resultado": aposta.get(
                        "resultado",
                    ),
                    "odd": _arredondar(
                        odd,
                        4,
                    ),
                    "mediana_grupo": (
                        _arredondar(
                            mediana_valores,
                            4,
                        )
                    ),
                    "desvio_percentual": (
                        _arredondar(
                            desvio_percentual,
                            4,
                        )
                    ),
                    "limite_percentual": (
                        _arredondar(
                            limite_percentual,
                            4,
                        )
                    ),
                }
            )

    return outliers


def _calcular_score_grupo(
    apostas: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Calcula o consenso de um resultado específico.

    Quanto menor a dispersão, maior o consenso.
    """

    valores = [
        _normalizar_numero(
            aposta.get(
                "odd",
            )
        )
        for aposta in apostas
    ]

    valores = [
        valor
        for valor in valores
        if valor > 1
    ]

    quantidade = len(
        valores,
    )

    if quantidade == 0:
        return {
            "score": 0.0,
            "quantidade_casas": 0,
            "media": 0.0,
            "mediana": 0.0,
            "minimo": 0.0,
            "maximo": 0.0,
            "amplitude_percentual": 0.0,
            "coeficiente_variacao": 0.0,
            "outliers": [],
        }

    media_valores = mean(
        valores,
    )

    mediana_valores = median(
        valores,
    )

    amplitude_percentual = (
        _calcular_amplitude_percentual(
            valores,
        )
    )

    coeficiente_variacao = (
        _calcular_coeficiente_variacao(
            valores,
        )
    )

    outliers = _detectar_outliers(
        apostas,
    )

    penalidade_dispersao = _limitar(
        coeficiente_variacao * 12,
    )

    penalidade_amplitude = _limitar(
        amplitude_percentual * 6,
    )

    proporcao_outliers = (
        len(
            outliers,
        )
        / quantidade
    )

    penalidade_outliers = _limitar(
        proporcao_outliers * 35,
    )

    bonus_casas = 0.0

    if quantidade >= 5:
        bonus_casas = 10.0
    elif quantidade == 4:
        bonus_casas = 8.0
    elif quantidade == 3:
        bonus_casas = 6.0
    elif quantidade == 2:
        bonus_casas = 3.0

    score_base = 100.0

    score = _limitar(
        score_base
        - penalidade_dispersao
        - penalidade_amplitude
        - penalidade_outliers
        + bonus_casas,
    )

    if quantidade == 1:
        score = min(
            score,
            35.0,
        )

    return {
        "score": score,
        "quantidade_casas": quantidade,
        "media": media_valores,
        "mediana": mediana_valores,
        "minimo": min(
            valores,
        ),
        "maximo": max(
            valores,
        ),
        "amplitude_percentual": (
            amplitude_percentual
        ),
        "coeficiente_variacao": (
            coeficiente_variacao
        ),
        "outliers": outliers,
        "penalidades": {
            "dispersao": (
                penalidade_dispersao
            ),
            "amplitude": (
                penalidade_amplitude
            ),
            "outliers": (
                penalidade_outliers
            ),
        },
        "bonus_casas": bonus_casas,
    }


def _classificar_consenso(
    score: float,
) -> str:
    """
    Classifica o nível de consenso.
    """

    if score >= 90:
        return CONSENSO_MUITO_ALTO

    if score >= 75:
        return CONSENSO_ALTO

    if score >= 55:
        return CONSENSO_MODERADO

    if score >= 35:
        return CONSENSO_BAIXO

    return CONSENSO_MUITO_BAIXO


def _obter_confianca(
    *,
    total_casas: int,
    total_resultados: int,
    grupos_com_duas_ou_mais: int,
) -> str:
    """
    Mede a confiança da própria análise.
    """

    pontos = 0

    if total_resultados > 0:
        pontos += 20

    if total_resultados >= 2:
        pontos += 15

    if total_casas >= 2:
        pontos += 20

    if total_casas >= 4:
        pontos += 20

    if grupos_com_duas_ou_mais >= 1:
        pontos += 15

    if grupos_com_duas_ou_mais >= 2:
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


def _gerar_fatores_consenso(
    *,
    score: float,
    coeficiente_medio: float,
    amplitude_media: float,
    total_outliers: int,
    total_casas: int,
) -> list[str]:
    """
    Gera fatores positivos de consenso.
    """

    fatores: list[str] = []

    if score >= 90:
        fatores.append(
            "As casas apresentam consenso "
            "muito elevado."
        )
    elif score >= 75:
        fatores.append(
            "As casas apresentam bom alinhamento "
            "nas cotações."
        )

    if coeficiente_medio <= 1:
        fatores.append(
            "A dispersão relativa entre as odds "
            "é muito baixa."
        )
    elif coeficiente_medio <= 2.5:
        fatores.append(
            "A dispersão relativa entre as odds "
            "é controlada."
        )

    if amplitude_media <= 2:
        fatores.append(
            "A amplitude média entre as casas "
            "é reduzida."
        )

    if total_outliers == 0:
        fatores.append(
            "Nenhuma odd fora da curva foi detectada."
        )

    if total_casas >= 5:
        fatores.append(
            "A análise possui boa cobertura de casas."
        )
    elif total_casas >= 3:
        fatores.append(
            "A análise possui quantidade adequada "
            "de casas."
        )

    return fatores


def _gerar_fatores_divergencia(
    *,
    score: float,
    coeficiente_medio: float,
    amplitude_media: float,
    outliers: list[dict[str, Any]],
    grupos_unicos: int,
) -> list[str]:
    """
    Gera fatores que indicam divergência.
    """

    fatores: list[str] = []

    if score < 35:
        fatores.append(
            "As casas apresentam baixa concordância "
            "nas cotações."
        )
    elif score < 55:
        fatores.append(
            "Existe divergência relevante entre "
            "as casas."
        )

    if coeficiente_medio >= 5:
        fatores.append(
            "A dispersão relativa das odds é elevada."
        )
    elif coeficiente_medio >= 2.5:
        fatores.append(
            "A dispersão relativa das odds é moderada."
        )

    if amplitude_media >= 8:
        fatores.append(
            "A amplitude entre as melhores e piores "
            "cotações é muito elevada."
        )
    elif amplitude_media >= 4:
        fatores.append(
            "Há diferença relevante entre as "
            "cotações disponíveis."
        )

    if outliers:
        fatores.append(
            f"Foram detectadas {len(outliers)} "
            "odd(s) fora da curva."
        )

    if grupos_unicos > 0:
        fatores.append(
            f"{grupos_unicos} resultado(s) possui(em) "
            "apenas uma casa disponível."
        )

    return fatores


def _gerar_resumo(
    classificacao: str,
) -> str:
    """
    Gera resumo legível.
    """

    if classificacao == CONSENSO_MUITO_ALTO:
        return (
            "As casas apresentam consenso muito alto "
            "e baixa dispersão nas cotações."
        )

    if classificacao == CONSENSO_ALTO:
        return (
            "As casas apresentam bom nível de "
            "alinhamento."
        )

    if classificacao == CONSENSO_MODERADO:
        return (
            "O mercado apresenta consenso moderado "
            "entre as casas."
        )

    if classificacao == CONSENSO_BAIXO:
        return (
            "O mercado apresenta baixa concordância "
            "entre as casas."
        )

    return (
        "As casas apresentam consenso muito baixo "
        "ou dados insuficientes para uma conclusão "
        "confiável."
    )


def analisar_consenso(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Executa o Consensus Engine.

    O score representa o alinhamento entre as casas:

    0   = mercado muito divergente
    100 = mercado altamente alinhado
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

    grupos = _agrupar_por_resultado(
        snapshot,
    )

    analises_grupos: list[
        dict[str, Any]
    ] = []

    todos_outliers: list[
        dict[str, Any]
    ] = []

    scores: list[float] = []

    coeficientes: list[float] = []

    amplitudes: list[float] = []

    grupos_com_duas_ou_mais = 0
    grupos_unicos = 0

    casas_unicas: set[str] = set()

    for resultado, apostas in grupos.items():
        analise = _calcular_score_grupo(
            apostas,
        )

        quantidade_casas = (
            _normalizar_inteiro(
                analise.get(
                    "quantidade_casas",
                )
            )
        )

        if quantidade_casas >= 2:
            grupos_com_duas_ou_mais += 1
        elif quantidade_casas == 1:
            grupos_unicos += 1

        for aposta in apostas:
            casa = _normalizar_texto(
                aposta.get(
                    "casa",
                ),
                "",
            )

            if casa:
                casas_unicas.add(
                    casa,
                )

        outliers = _normalizar_lista(
            analise.get(
                "outliers",
            )
        )

        todos_outliers.extend(
            [
                item
                for item in outliers
                if isinstance(
                    item,
                    dict,
                )
            ]
        )

        score_grupo = _normalizar_numero(
            analise.get(
                "score",
            )
        )

        scores.append(
            score_grupo,
        )

        coeficientes.append(
            _normalizar_numero(
                analise.get(
                    "coeficiente_variacao",
                )
            )
        )

        amplitudes.append(
            _normalizar_numero(
                analise.get(
                    "amplitude_percentual",
                )
            )
        )

        analises_grupos.append(
            {
                "resultado": resultado,
                "score": _arredondar(
                    score_grupo,
                ),
                "classification": (
                    _classificar_consenso(
                        score_grupo,
                    )
                ),
                "quantidade_casas": (
                    quantidade_casas
                ),
                "media_odd": _arredondar(
                    analise.get(
                        "media",
                    ),
                    4,
                ),
                "mediana_odd": _arredondar(
                    analise.get(
                        "mediana",
                    ),
                    4,
                ),
                "menor_odd": _arredondar(
                    analise.get(
                        "minimo",
                    ),
                    4,
                ),
                "maior_odd": _arredondar(
                    analise.get(
                        "maximo",
                    ),
                    4,
                ),
                "amplitude_percentual": (
                    _arredondar(
                        analise.get(
                            "amplitude_percentual",
                        ),
                        4,
                    )
                ),
                "coeficiente_variacao": (
                    _arredondar(
                        analise.get(
                            "coeficiente_variacao",
                        ),
                        4,
                    )
                ),
                "outliers": outliers,
            }
        )

    if scores:
        score_medio = mean(
            scores,
        )

        score_minimo = min(
            scores,
        )

        score_final = _limitar(
            score_medio * 0.75
            + score_minimo * 0.25,
        )
    else:
        score_medio = 0.0
        score_minimo = 0.0
        score_final = 0.0

    coeficiente_medio = (
        mean(
            coeficientes,
        )
        if coeficientes
        else 0.0
    )

    amplitude_media = (
        mean(
            amplitudes,
        )
        if amplitudes
        else 0.0
    )

    classificacao = _classificar_consenso(
        score_final,
    )

    confidence = _obter_confianca(
        total_casas=len(
            casas_unicas,
        ),
        total_resultados=len(
            grupos,
        ),
        grupos_com_duas_ou_mais=(
            grupos_com_duas_ou_mais
        ),
    )

    consensus_factors = (
        _gerar_fatores_consenso(
            score=score_final,
            coeficiente_medio=(
                coeficiente_medio
            ),
            amplitude_media=(
                amplitude_media
            ),
            total_outliers=len(
                todos_outliers,
            ),
            total_casas=len(
                casas_unicas,
            ),
        )
    )

    divergence_factors = (
        _gerar_fatores_divergencia(
            score=score_final,
            coeficiente_medio=(
                coeficiente_medio
            ),
            amplitude_media=(
                amplitude_media
            ),
            outliers=todos_outliers,
            grupos_unicos=grupos_unicos,
        )
    )

    status = (
        STATUS_OK
        if grupos
        else STATUS_DADOS_INSUFICIENTES
    )

    return {
        "engine": "CONSENSUS_ENGINE",
        "engine_version": (
            CONSENSUS_ENGINE_VERSION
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
            "quantidade_apostas": len(
                snapshot,
            ),
            "quantidade_casas": len(
                casas_unicas,
            ),
            "quantidade_resultados": len(
                grupos,
            ),
            "grupos_com_duas_ou_mais_casas": (
                grupos_com_duas_ou_mais
            ),
            "grupos_com_uma_casa": (
                grupos_unicos
            ),
            "score_medio_resultados": (
                _arredondar(
                    score_medio,
                )
            ),
            "menor_score_resultado": (
                _arredondar(
                    score_minimo,
                )
            ),
            "coeficiente_variacao_medio": (
                _arredondar(
                    coeficiente_medio,
                    4,
                )
            ),
            "amplitude_media_percentual": (
                _arredondar(
                    amplitude_media,
                    4,
                )
            ),
            "quantidade_outliers": len(
                todos_outliers,
            ),
        },
        "consensus_factors": (
            consensus_factors
        ),
        "divergence_factors": (
            divergence_factors
        ),
        "outliers": todos_outliers,
        "results_analysis": (
            analises_grupos
        ),
        "bookmakers": sorted(
            casas_unicas,
        ),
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
            "O Consensus Score mede o alinhamento "
            "estatístico entre as cotações disponíveis. "
            "Uma odd fora da curva pode representar "
            "oportunidade, atraso de atualização ou erro "
            "de precificação e deve ser verificada."
        ),
    }


def executar_consensus_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Nome público alternativo para o Orchestrator.
    """

    return analisar_consenso(
        surebet,
    )


def obter_consensus_score(
    surebet: dict[str, Any],
) -> float:
    """
    Retorna somente o score de consenso.
    """

    resultado = analisar_consenso(
        surebet,
    )

    return _normalizar_numero(
        resultado.get(
            "score",
        )
    )


def enriquecer_com_consensus_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Adiciona o resultado sem remover os campos
    existentes da surebet.
    """

    resultado = analisar_consenso(
        surebet,
    )

    return {
        **surebet,
        "consensus_engine": resultado,
        "consensus_engine_score": (
            resultado["score"]
        ),
        "consensus_engine_classification": (
            resultado["classification"]
        ),
        "consensus_engine_confidence": (
            resultado["confidence"]
        ),
    }