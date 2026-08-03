from __future__ import annotations

import logging
import math
from typing import Any, Iterable

from app.intelligence.engines.near_models import (
    NearOdd,
    NearSurebetMetrics,
    NearSurebetResult,
)
from app.intelligence.engines.near_rules import (
    CLASSIFICATION_DADOS_INSUFICIENTES,
    CLASSIFICATION_IGNORAR,
    CLASSIFICATION_MUITO_PROXIMA,
    CLASSIFICATION_OBSERVAR,
    CLASSIFICATION_PROXIMA,
    CLASSIFICATION_QUASE_PRONTA,
    CLASSIFICATION_SUREBET,
    arredondar,
    calcular_confianca_near,
    calcular_distancia_percentual,
    calcular_distancia_surebet,
    calcular_lucro_teorico_percentual,
    calcular_near_score,
    calcular_odd_alvo_media,
    calcular_soma_probabilidades,
    calcular_variacao_odd_necessaria_percentual,
    classificar_near_surebet,
    definir_prioridade_near,
    deve_monitorar_near,
    extrair_valor_odd,
    gerar_resumo_near,
    normalizar_inteiro,
    normalizar_numero,
)
from app.scanner.calculator import (
    obter_melhores_odds,
)


LOGGER = logging.getLogger(__name__)

NEAR_SUREBET_ENGINE_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"
STATUS_ERRO = "ERRO"
STATUS_IGNORADO = "IGNORADO"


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


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna apenas dicionários válidos.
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
    Retorna apenas listas válidas.
    """

    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _obter_id_jogo(
    jogo: dict[str, Any],
) -> Any:
    """
    Obtém o identificador do jogo.
    """

    return jogo.get(
        "id",
        jogo.get(
            "evento_id",
            jogo.get(
                "event_id",
            ),
        ),
    )


def _obter_mandante(
    jogo: dict[str, Any],
) -> str:
    """
    Obtém o nome do mandante.
    """

    return _normalizar_texto(
        jogo.get(
            "home_team",
            jogo.get(
                "mandante",
            ),
        ),
    )


def _obter_visitante(
    jogo: dict[str, Any],
) -> str:
    """
    Obtém o nome do visitante.
    """

    return _normalizar_texto(
        jogo.get(
            "away_team",
            jogo.get(
                "visitante",
            ),
        ),
    )


def _obter_inicio(
    jogo: dict[str, Any],
) -> Any:
    """
    Obtém o horário de início da partida.
    """

    return jogo.get(
        "commence_time",
        jogo.get(
            "inicio",
        ),
    )


def _obter_esporte(
    jogo: dict[str, Any],
) -> str:
    """
    Obtém o esporte.
    """

    return _normalizar_texto(
        jogo.get(
            "sport_key",
            jogo.get(
                "esporte",
            ),
        ),
    )


def _obter_campeonato(
    jogo: dict[str, Any],
) -> str:
    """
    Obtém o campeonato.
    """

    return _normalizar_texto(
        jogo.get(
            "sport_title",
            jogo.get(
                "campeonato",
            ),
        ),
    )


def _obter_quantidade_casas_jogo(
    jogo: dict[str, Any],
) -> int:
    """
    Conta as casas disponíveis no jogo.
    """

    bookmakers = _normalizar_lista(
        jogo.get(
            "bookmakers",
        )
    )

    if bookmakers:
        return len(
            bookmakers,
        )

    return normalizar_inteiro(
        jogo.get(
            "quantidade_casas",
            0,
        )
    )


def _extrair_casa(
    dados_odd: Any,
) -> str:
    """
    Extrai o nome da casa associada à odd.
    """

    if not isinstance(
        dados_odd,
        dict,
    ):
        return "SEM_DADOS"

    return _normalizar_texto(
        dados_odd.get(
            "casa",
            dados_odd.get(
                "bookmaker",
                dados_odd.get(
                    "bookmaker_title",
                ),
            ),
        ),
    )


def _extrair_mercado(
    dados_odd: Any,
    mercado_padrao: str,
) -> str:
    """
    Extrai o mercado associado à odd.
    """

    if not isinstance(
        dados_odd,
        dict,
    ):
        return mercado_padrao

    return _normalizar_texto(
        dados_odd.get(
            "mercado",
            dados_odd.get(
                "market",
                mercado_padrao,
            ),
        ),
        mercado_padrao,
    )


def _montar_near_odds(
    melhores_odds: dict[str, Any],
    *,
    mercado: str,
) -> list[NearOdd]:
    """
    Converte as melhores odds em objetos NearOdd.
    """

    resultado: list[NearOdd] = []

    for nome_resultado, dados_odd in (
        melhores_odds.items()
    ):
        odd = extrair_valor_odd(
            dados_odd,
        )

        if odd <= 1:
            continue

        probabilidade = (
            1.0
            / odd
            * 100
        )

        resultado.append(
            NearOdd(
                resultado=_normalizar_texto(
                    nome_resultado,
                ),
                odd=arredondar(
                    odd,
                    4,
                ),
                casa=_extrair_casa(
                    dados_odd,
                ),
                mercado=_extrair_mercado(
                    dados_odd,
                    mercado,
                ),
                probabilidade_implicita=(
                    arredondar(
                        probabilidade,
                        4,
                    )
                ),
                metadata={
                    "raw": (
                        dados_odd
                        if isinstance(
                            dados_odd,
                            dict,
                        )
                        else {
                            "odd": dados_odd,
                        }
                    ),
                },
            )
        )

    return resultado


def _obter_casas_distintas(
    odds: Iterable[NearOdd],
) -> list[str]:
    """
    Retorna as casas distintas das odds selecionadas.
    """

    casas: list[str] = []

    for odd in odds:
        casa = _normalizar_texto(
            odd.casa,
        )

        if (
            casa != "SEM_DADOS"
            and casa not in casas
        ):
            casas.append(
                casa,
            )

    return casas


def _calcular_metricas(
    odds: list[NearOdd],
    *,
    quantidade_casas_jogo: int,
) -> NearSurebetMetrics:
    """
    Calcula as métricas matemáticas do motor.
    """

    valores = [
        odd.odd
        for odd in odds
        if odd.odd > 1
    ]

    soma = calcular_soma_probabilidades(
        valores,
    )

    near_score = calcular_near_score(
        soma,
    )

    odd_media = (
        sum(
            valores,
        )
        / len(
            valores,
        )
        if valores
        else 0.0
    )

    casas_distintas = _obter_casas_distintas(
        odds,
    )

    quantidade_casas = max(
        len(
            casas_distintas,
        ),
        quantidade_casas_jogo,
    )

    return NearSurebetMetrics(
        quantidade_odds=len(
            valores,
        ),
        quantidade_casas=quantidade_casas,
        soma_probabilidades=arredondar(
            soma,
            8,
        ),
        distancia_surebet=arredondar(
            calcular_distancia_surebet(
                soma,
            ),
            8,
        ),
        distancia_percentual=arredondar(
            calcular_distancia_percentual(
                soma,
            ),
            6,
        ),
        lucro_teorico_percentual=arredondar(
            calcular_lucro_teorico_percentual(
                soma,
            ),
            6,
        ),
        near_score=arredondar(
            near_score,
            2,
        ),
        odd_media=arredondar(
            odd_media,
            4,
        ),
        odd_minima=arredondar(
            min(
                valores,
            )
            if valores
            else 0.0,
            4,
        ),
        odd_maxima=arredondar(
            max(
                valores,
            )
            if valores
            else 0.0,
            4,
        ),
        odd_alvo_media=arredondar(
            calcular_odd_alvo_media(
                soma_probabilidades=soma,
                odd_media_atual=odd_media,
            ),
            4,
        ),
        variacao_odd_necessaria_percentual=(
            arredondar(
                calcular_variacao_odd_necessaria_percentual(
                    soma_probabilidades=soma,
                    quantidade_odds=len(
                        valores,
                    ),
                ),
                6,
            )
        ),
        quantidade_resultados=len(
            valores,
        ),
        mercados_validos=(
            1
            if valores
            else 0
        ),
    )


def _gerar_fatores_positivos(
    *,
    classificacao: str,
    metrics: NearSurebetMetrics,
) -> list[str]:
    """
    Gera os fatores positivos da análise.
    """

    fatores: list[str] = []

    if classificacao == CLASSIFICATION_SUREBET:
        fatores.append(
            "A soma das probabilidades está abaixo de 1."
        )

        fatores.append(
            "A combinação já possui lucro teórico positivo."
        )

    elif classificacao == CLASSIFICATION_QUASE_PRONTA:
        fatores.append(
            "A combinação está praticamente no limite de arbitragem."
        )

    elif classificacao == CLASSIFICATION_MUITO_PROXIMA:
        fatores.append(
            "A combinação está muito próxima de se tornar uma surebet."
        )

    elif classificacao == CLASSIFICATION_PROXIMA:
        fatores.append(
            "Uma mudança moderada nas odds pode gerar arbitragem."
        )

    elif classificacao == CLASSIFICATION_OBSERVAR:
        fatores.append(
            "A oportunidade está dentro da faixa de monitoramento."
        )

    if metrics.near_score >= 90:
        fatores.append(
            "O Near Score está em nível muito elevado."
        )

    elif metrics.near_score >= 80:
        fatores.append(
            "O Near Score está em nível elevado."
        )

    if metrics.quantidade_casas >= 10:
        fatores.append(
            "O jogo possui boa cobertura de casas."
        )

    if metrics.quantidade_odds >= 3:
        fatores.append(
            "Todos os resultados principais possuem odds válidas."
        )

    return fatores


def _gerar_fatores_atencao(
    *,
    classificacao: str,
    metrics: NearSurebetMetrics,
) -> list[str]:
    """
    Gera fatores que exigem atenção.
    """

    fatores: list[str] = []

    if metrics.quantidade_odds < 3:
        fatores.append(
            "A combinação não possui três resultados válidos."
        )

    if metrics.quantidade_casas < 2:
        fatores.append(
            "A quantidade de casas disponíveis é limitada."
        )

    if (
        metrics.soma_probabilidades
        >= 1.0
    ):
        fatores.append(
            "A oportunidade ainda não representa uma surebet real."
        )

    if (
        classificacao
        == CLASSIFICATION_OBSERVAR
    ):
        fatores.append(
            "A distância até a arbitragem ainda é relevante."
        )

    if (
        classificacao
        == CLASSIFICATION_IGNORAR
    ):
        fatores.append(
            "A combinação está distante do limite de arbitragem."
        )

    if (
        metrics.variacao_odd_necessaria_percentual
        > 2
    ):
        fatores.append(
            "As odds ainda precisam de uma variação significativa."
        )

    return fatores


def _definir_status(
    *,
    classificacao: str,
    quantidade_odds: int,
) -> str:
    """
    Define o status técnico da análise.
    """

    if quantidade_odds < 2:
        return STATUS_DADOS_INSUFICIENTES

    if classificacao == CLASSIFICATION_IGNORAR:
        return STATUS_IGNORADO

    if (
        classificacao
        == CLASSIFICATION_DADOS_INSUFICIENTES
    ):
        return STATUS_DADOS_INSUFICIENTES

    return STATUS_OK


def analisar_near_surebet(
    jogo: dict[str, Any],
    *,
    mercado: str = "h2h",
    score_minimo_monitoramento: float = 40.0,
) -> dict[str, Any]:
    """
    Executa o Near Surebet Engine para um jogo.

    O jogo deve possuir a estrutura retornada pela
    API de odds, incluindo bookmakers e mercados.
    """

    if not isinstance(
        jogo,
        dict,
    ):
        raise TypeError(
            "O jogo deve ser um dicionário."
        )

    melhores_odds = obter_melhores_odds(
        jogo,
    )

    if not isinstance(
        melhores_odds,
        dict,
    ):
        melhores_odds = {}

    odds = _montar_near_odds(
        melhores_odds,
        mercado=mercado,
    )

    metrics = _calcular_metricas(
        odds,
        quantidade_casas_jogo=(
            _obter_quantidade_casas_jogo(
                jogo,
            )
        ),
    )

    classificacao = classificar_near_surebet(
        metrics.soma_probabilidades,
    )

    prioridade = definir_prioridade_near(
        classificacao=classificacao,
        near_score=metrics.near_score,
    )

    monitorar = deve_monitorar_near(
        classificacao=classificacao,
        near_score=metrics.near_score,
        score_minimo=(
            score_minimo_monitoramento
        ),
    )

    confianca = calcular_confianca_near(
        quantidade_odds=(
            metrics.quantidade_odds
        ),
        quantidade_casas=(
            metrics.quantidade_casas
        ),
        soma_probabilidades=(
            metrics.soma_probabilidades
        ),
    )

    status = _definir_status(
        classificacao=classificacao,
        quantidade_odds=(
            metrics.quantidade_odds
        ),
    )

    resultado = NearSurebetResult(
        engine="NEAR_SUREBET_ENGINE",
        engine_version=(
            NEAR_SUREBET_ENGINE_VERSION
        ),
        status=status,
        classification=classificacao,
        priority=prioridade,
        confidence=confianca,
        monitor=monitorar,
        near_score=metrics.near_score,
        summary=gerar_resumo_near(
            classificacao=classificacao,
            soma_probabilidades=(
                metrics.soma_probabilidades
            ),
            near_score=metrics.near_score,
        ),
        metrics=metrics,
        odds=odds,
        positive_factors=(
            _gerar_fatores_positivos(
                classificacao=classificacao,
                metrics=metrics,
            )
        ),
        attention_factors=(
            _gerar_fatores_atencao(
                classificacao=classificacao,
                metrics=metrics,
            )
        ),
        metadata={
            "jogo_id": _obter_id_jogo(
                jogo,
            ),
            "mandante": _obter_mandante(
                jogo,
            ),
            "visitante": _obter_visitante(
                jogo,
            ),
            "inicio": _obter_inicio(
                jogo,
            ),
            "esporte": _obter_esporte(
                jogo,
            ),
            "campeonato": (
                _obter_campeonato(
                    jogo,
                )
            ),
            "mercado": mercado,
            "casas_utilizadas": (
                _obter_casas_distintas(
                    odds,
                )
            ),
            "score_minimo_monitoramento": (
                normalizar_numero(
                    score_minimo_monitoramento,
                    40.0,
                )
            ),
        },
    )

    return resultado.to_dict()


def analisar_near_surebet_seguro(
    jogo: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o Near Surebet Engine sem propagar falhas.
    """

    try:
        return analisar_near_surebet(
            jogo,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do "
            "Near Surebet Engine."
        )

        return NearSurebetResult(
            engine="NEAR_SUREBET_ENGINE",
            engine_version=(
                NEAR_SUREBET_ENGINE_VERSION
            ),
            status=STATUS_ERRO,
            classification=(
                CLASSIFICATION_DADOS_INSUFICIENTES
            ),
            priority="SEM_DADOS",
            confidence="SEM_DADOS",
            monitor=False,
            near_score=0.0,
            summary=(
                "Não foi possível analisar a "
                "proximidade da oportunidade."
            ),
            metadata={
                "jogo_id": (
                    _obter_id_jogo(
                        jogo,
                    )
                    if isinstance(
                        jogo,
                        dict,
                    )
                    else None
                ),
                "erro": str(
                    erro,
                ),
            },
            attention_factors=[
                "O Near Surebet Engine encontrou "
                "um erro durante a análise."
            ],
        ).to_dict()


def analisar_near_surebets_lote(
    jogos: list[Any],
    *,
    mercado: str = "h2h",
    score_minimo_monitoramento: float = 40.0,
    apenas_monitoraveis: bool = True,
    ordenar: bool = True,
) -> dict[str, Any]:
    """
    Analisa uma lista de jogos.
    """

    if not isinstance(
        jogos,
        list,
    ):
        raise TypeError(
            "jogos deve ser uma lista."
        )

    resultados: list[
        dict[str, Any]
    ] = []

    erros = 0

    for indice, jogo in enumerate(
        jogos,
    ):
        resultado = analisar_near_surebet_seguro(
            jogo,
            mercado=mercado,
            score_minimo_monitoramento=(
                score_minimo_monitoramento
            ),
        )

        resultado[
            "batch_index"
        ] = indice

        if (
            resultado.get(
                "status",
            )
            == STATUS_ERRO
        ):
            erros += 1

        if (
            not apenas_monitoraveis
            or bool(
                resultado.get(
                    "monitor",
                    False,
                )
            )
        ):
            resultados.append(
                resultado,
            )

    if ordenar:
        resultados.sort(
            key=lambda item: (
                normalizar_numero(
                    item.get(
                        "near_score",
                        0.0,
                    )
                ),
                normalizar_numero(
                    _normalizar_objeto(
                        item.get(
                            "metrics",
                        )
                    ).get(
                        "lucro_teorico_percentual",
                        0.0,
                    )
                ),
            ),
            reverse=True,
        )

    classificacoes: dict[
        str,
        int,
    ] = {
        CLASSIFICATION_SUREBET: 0,
        CLASSIFICATION_QUASE_PRONTA: 0,
        CLASSIFICATION_MUITO_PROXIMA: 0,
        CLASSIFICATION_PROXIMA: 0,
        CLASSIFICATION_OBSERVAR: 0,
        CLASSIFICATION_IGNORAR: 0,
        CLASSIFICATION_DADOS_INSUFICIENTES: 0,
    }

    for item in resultados:
        classificacao = _normalizar_texto(
            item.get(
                "classification",
            ),
            CLASSIFICATION_DADOS_INSUFICIENTES,
        ).upper()

        if classificacao not in classificacoes:
            classificacao = (
                CLASSIFICATION_DADOS_INSUFICIENTES
            )

        classificacoes[
            classificacao
        ] += 1

    return {
        "engine": "NEAR_SUREBET_ENGINE_BATCH",
        "engine_version": (
            NEAR_SUREBET_ENGINE_VERSION
        ),
        "status": (
            STATUS_OK
            if resultados
            else STATUS_DADOS_INSUFICIENTES
        ),
        "total_received": len(
            jogos,
        ),
        "total_returned": len(
            resultados,
        ),
        "total_errors": erros,
        "only_monitorable": bool(
            apenas_monitoraveis
        ),
        "score_minimo_monitoramento": (
            normalizar_numero(
                score_minimo_monitoramento,
                40.0,
            )
        ),
        "classifications": classificacoes,
        "items": resultados,
    }


def enriquecer_jogo_com_near_surebet(
    jogo: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Adiciona a análise Near Surebet ao jogo original.
    """

    resultado = analisar_near_surebet_seguro(
        jogo,
        **kwargs,
    )

    metrics = _normalizar_objeto(
        resultado.get(
            "metrics",
        )
    )

    return {
        **jogo,
        "near_surebet_engine": resultado,
        "near_surebet_score": (
            resultado.get(
                "near_score",
                0.0,
            )
        ),
        "near_surebet_classification": (
            resultado.get(
                "classification",
                CLASSIFICATION_DADOS_INSUFICIENTES,
            )
        ),
        "near_surebet_priority": (
            resultado.get(
                "priority",
                "SEM_DADOS",
            )
        ),
        "near_surebet_monitor": (
            resultado.get(
                "monitor",
                False,
            )
        ),
        "near_surebet_distance": (
            metrics.get(
                "distancia_surebet",
                0.0,
            )
        ),
        "near_surebet_theoretical_profit": (
            metrics.get(
                "lucro_teorico_percentual",
                0.0,
            )
        ),
    }


def obter_near_score(
    jogo: dict[str, Any],
    **kwargs: Any,
) -> float:
    """
    Retorna somente o Near Score.
    """

    resultado = analisar_near_surebet(
        jogo,
        **kwargs,
    )

    return normalizar_numero(
        resultado.get(
            "near_score",
            0.0,
        )
    )