from __future__ import annotations

import logging
import math
from typing import Any

from app.intelligence.similarity.distance import (
    METRIC_COMBINED,
    SUPPORTED_METRICS,
)
from app.intelligence.similarity.similarity_index import (
    buscar_similares,
)


LOGGER = logging.getLogger(__name__)

SIMILARITY_ENGINE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_SEM_RESULTADOS = "SEM_RESULTADOS"
STATUS_DADOS_INSUFICIENTES = (
    "DADOS_INSUFICIENTES"
)
STATUS_ERRO = "ERRO"

SIMILARIDADE_QUASE_IDENTICA = (
    "QUASE_IDENTICA"
)
SIMILARIDADE_MUITO_ALTA = "MUITO_ALTA"
SIMILARIDADE_ALTA = "ALTA"
SIMILARIDADE_MODERADA = "MODERADA"
SIMILARIDADE_BAIXA = "BAIXA"
SIMILARIDADE_MUITO_BAIXA = "MUITO_BAIXA"


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor para float finito.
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
    Converte um valor para inteiro não negativo.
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
    maximo: float = 100.0,
) -> float:
    """
    Mantém um número dentro de um intervalo.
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
    Normaliza e arredonda um número.
    """

    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _normalizar_metrica(
    valor: Any,
) -> str:
    """
    Normaliza a métrica de comparação.
    """

    metrica = _normalizar_texto(
        valor,
        METRIC_COMBINED,
    ).upper()

    if metrica not in SUPPORTED_METRICS:
        raise ValueError(
            "Métrica de similaridade inválida. "
            "Opções disponíveis: "
            + ", ".join(
                SUPPORTED_METRICS,
            )
            + "."
        )

    return metrica


def _obter_estatisticas(
    resultado_busca: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o bloco de estatísticas da busca.
    """

    estatisticas = _normalizar_objeto(
        resultado_busca.get(
            "statistics",
        )
    )

    if estatisticas:
        return estatisticas

    ranking = _normalizar_objeto(
        resultado_busca.get(
            "ranking",
        )
    )

    return _normalizar_objeto(
        ranking.get(
            "statistics",
        )
    )


def _obter_matches(
    resultado_busca: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Obtém somente correspondências válidas.
    """

    matches = _normalizar_lista(
        resultado_busca.get(
            "matches",
        )
    )

    return [
        item
        for item in matches
        if isinstance(
            item,
            dict,
        )
    ]


def _obter_processing(
    resultado_busca: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém os dados de processamento da busca.
    """

    return _normalizar_objeto(
        resultado_busca.get(
            "processing",
        )
    )


def _obter_filters(
    resultado_busca: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém os filtros utilizados.
    """

    return _normalizar_objeto(
        resultado_busca.get(
            "filters",
        )
    )


def _obter_melhor_score(
    estatisticas: dict[str, Any],
    matches: list[dict[str, Any]],
) -> float:
    """
    Obtém o maior score de similaridade.
    """

    valor = estatisticas.get(
        "melhor_similarity_score",
    )

    if valor is not None:
        return _limitar(
            _normalizar_numero(
                valor,
            )
        )

    scores = [
        _normalizar_numero(
            item.get(
                "similarity_score",
                item.get(
                    "final_score",
                ),
            )
        )
        for item in matches
    ]

    if not scores:
        return 0.0

    return _limitar(
        max(
            scores,
        )
    )


def _obter_score_medio(
    estatisticas: dict[str, Any],
    matches: list[dict[str, Any]],
) -> float:
    """
    Obtém a média dos scores de similaridade.
    """

    valor = estatisticas.get(
        "similaridade_media",
    )

    if valor is not None:
        return _limitar(
            _normalizar_numero(
                valor,
            )
        )

    scores = [
        _normalizar_numero(
            item.get(
                "similarity_score",
                item.get(
                    "final_score",
                ),
            )
        )
        for item in matches
    ]

    if not scores:
        return 0.0

    return _limitar(
        sum(
            scores,
        )
        / len(
            scores,
        )
    )


def _calcular_score_historico(
    *,
    melhor_score: float,
    score_medio: float,
    total_casos: int,
    casos_rotulados: int,
    taxa_sobrevivencia: float | None,
) -> float:
    """
    Calcula o score consolidado do Similarity Engine.

    O resultado considera:

    - melhor correspondência;
    - similaridade média;
    - quantidade de casos;
    - quantidade de casos rotulados;
    - taxa histórica de sobrevivência.
    """

    if total_casos <= 0:
        return 0.0

    score_volume = _limitar(
        total_casos
        / 20
        * 100,
    )

    score_rotulagem = _limitar(
        (
            casos_rotulados
            / total_casos
        )
        * 100
        if total_casos > 0
        else 0.0
    )

    score_sobrevivencia = (
        _limitar(
            taxa_sobrevivencia,
        )
        if taxa_sobrevivencia
        is not None
        else 50.0
    )

    score = (
        melhor_score * 0.35
        + score_medio * 0.25
        + score_sobrevivencia * 0.20
        + score_volume * 0.10
        + score_rotulagem * 0.10
    )

    return _limitar(
        score,
    )


def _classificar_similaridade(
    score: float,
) -> str:
    """
    Classifica o score consolidado.
    """

    if score >= 95:
        return SIMILARIDADE_QUASE_IDENTICA

    if score >= 85:
        return SIMILARIDADE_MUITO_ALTA

    if score >= 70:
        return SIMILARIDADE_ALTA

    if score >= 50:
        return SIMILARIDADE_MODERADA

    if score >= 30:
        return SIMILARIDADE_BAIXA

    return SIMILARIDADE_MUITO_BAIXA


def _obter_confianca(
    *,
    total_casos: int,
    casos_rotulados: int,
    melhor_score: float,
    score_medio: float,
) -> str:
    """
    Mede a confiança do próprio Similarity Engine.
    """

    pontos = 0

    if total_casos >= 1:
        pontos += 15

    if total_casos >= 5:
        pontos += 15

    if total_casos >= 10:
        pontos += 15

    if total_casos >= 20:
        pontos += 10

    if casos_rotulados >= 1:
        pontos += 10

    if casos_rotulados >= 5:
        pontos += 10

    if melhor_score >= 90:
        pontos += 15
    elif melhor_score >= 75:
        pontos += 8

    if score_medio >= 85:
        pontos += 10
    elif score_medio >= 70:
        pontos += 5

    if pontos >= 85:
        return "MUITO_ALTA"

    if pontos >= 65:
        return "ALTA"

    if pontos >= 45:
        return "MEDIA"

    if pontos >= 25:
        return "BAIXA"

    return "MUITO_BAIXA"


def _gerar_fatores_positivos(
    *,
    total_casos: int,
    casos_rotulados: int,
    melhor_score: float,
    score_medio: float,
    taxa_sobrevivencia: float | None,
    tempo_medio_vida: float | None,
    lucro_final_medio: float | None,
) -> list[str]:
    """
    Gera fatores positivos com base no histórico.
    """

    fatores: list[str] = []

    if melhor_score >= 95:
        fatores.append(
            "Foi encontrado um caso histórico "
            "quase idêntico."
        )
    elif melhor_score >= 85:
        fatores.append(
            "Foi encontrado um caso histórico "
            "com similaridade muito alta."
        )
    elif melhor_score >= 70:
        fatores.append(
            "Existem casos históricos com boa "
            "similaridade."
        )

    if score_medio >= 85:
        fatores.append(
            "Os melhores casos apresentam "
            "similaridade média muito elevada."
        )
    elif score_medio >= 70:
        fatores.append(
            "A similaridade média dos casos "
            "selecionados é favorável."
        )

    if total_casos >= 20:
        fatores.append(
            "A análise possui bom volume de casos "
            "históricos."
        )
    elif total_casos >= 5:
        fatores.append(
            "Existe uma base histórica relevante "
            "para comparação."
        )

    if casos_rotulados >= 5:
        fatores.append(
            "A análise utiliza múltiplos casos com "
            "resultado observado."
        )

    if (
        taxa_sobrevivencia is not None
        and taxa_sobrevivencia >= 80
    ):
        fatores.append(
            "A taxa histórica de sobrevivência dos "
            "casos semelhantes é elevada."
        )
    elif (
        taxa_sobrevivencia is not None
        and taxa_sobrevivencia >= 60
    ):
        fatores.append(
            "A maioria dos casos semelhantes "
            "sobreviveu."
        )

    if (
        tempo_medio_vida is not None
        and tempo_medio_vida >= 10
    ):
        fatores.append(
            "Os casos semelhantes apresentaram "
            "boa duração média."
        )

    if (
        lucro_final_medio is not None
        and lucro_final_medio > 0
    ):
        fatores.append(
            "Os casos semelhantes apresentaram "
            "lucro final médio positivo."
        )

    return fatores


def _gerar_fatores_atencao(
    *,
    total_casos: int,
    casos_rotulados: int,
    score_medio: float,
    taxa_sobrevivencia: float | None,
    taxa_desaparecimento: float | None,
    tempo_medio_vida: float | None,
) -> list[str]:
    """
    Gera fatores que reduzem a confiança.
    """

    fatores: list[str] = []

    if total_casos == 0:
        fatores.append(
            "Nenhum caso histórico semelhante "
            "foi encontrado."
        )

        return fatores

    if total_casos < 5:
        fatores.append(
            "A quantidade de casos semelhantes "
            "ainda é pequena."
        )

    if casos_rotulados == 0:
        fatores.append(
            "Os casos encontrados ainda não possuem "
            "resultado observado."
        )
    elif casos_rotulados < 5:
        fatores.append(
            "A quantidade de casos rotulados ainda "
            "é limitada."
        )

    if score_medio < 70:
        fatores.append(
            "A similaridade média dos casos "
            "encontrados é moderada ou baixa."
        )

    if (
        taxa_sobrevivencia is not None
        and taxa_sobrevivencia < 50
    ):
        fatores.append(
            "Menos da metade dos casos semelhantes "
            "sobreviveu."
        )

    if (
        taxa_desaparecimento is not None
        and taxa_desaparecimento >= 50
    ):
        fatores.append(
            "A taxa histórica de desaparecimento "
            "é elevada."
        )

    if (
        tempo_medio_vida is not None
        and tempo_medio_vida < 3
    ):
        fatores.append(
            "Os casos semelhantes apresentaram "
            "tempo médio de vida reduzido."
        )

    return fatores


def _gerar_resumo(
    *,
    total_casos: int,
    melhor_score: float,
    taxa_sobrevivencia: float | None,
) -> str:
    """
    Gera um resumo legível da análise.
    """

    if total_casos == 0:
        return (
            "Nenhum caso histórico semelhante foi "
            "encontrado com os filtros atuais."
        )

    if (
        melhor_score >= 90
        and taxa_sobrevivencia is not None
        and taxa_sobrevivencia >= 70
    ):
        return (
            "A oportunidade possui forte semelhança "
            "com casos históricos que apresentaram "
            "boa taxa de sobrevivência."
        )

    if melhor_score >= 85:
        return (
            "A oportunidade possui similaridade "
            "muito alta com casos históricos."
        )

    if melhor_score >= 70:
        return (
            "A oportunidade possui boa semelhança "
            "com casos históricos disponíveis."
        )

    return (
        "Os casos encontrados apresentam semelhança "
        "limitada e devem ser utilizados com cautela."
    )


def _obter_status(
    *,
    status_busca: str,
    total_casos: int,
    casos_rotulados: int,
) -> str:
    """
    Define o status público do motor.
    """

    if status_busca == STATUS_ERRO:
        return STATUS_ERRO

    if total_casos <= 0:
        return STATUS_SEM_RESULTADOS

    if casos_rotulados <= 0:
        return STATUS_DADOS_INSUFICIENTES

    return STATUS_OK


def analisar_similaridade(
    surebet: dict[str, Any],
    *,
    metrica: str = METRIC_COMBINED,
    score_minimo: float = 70.0,
    top_k: int | None = 10,
    filtrar_mesmo_mercado: bool = True,
    filtrar_mesmo_esporte: bool = False,
    filtrar_mesmo_campeonato: bool = False,
    apenas_rotulados: bool = True,
    excluir_propria_amostra: bool = True,
    remover_repetidos: bool = True,
    indice: Any = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o Similarity Engine.

    O motor:

    - transforma a surebet em vetor;
    - busca casos históricos;
    - calcula similaridade;
    - constrói ranking;
    - calcula estatísticas;
    - gera fatores explicativos.

    O score representa a força do apoio histórico:

    0   = nenhum apoio histórico
    100 = apoio histórico extremamente forte
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    metrica_normalizada = (
        _normalizar_metrica(
            metrica,
        )
    )

    resultado_busca = buscar_similares(
        surebet,
        indice=indice,
        metrica=metrica_normalizada,
        score_minimo=score_minimo,
        top_k=top_k,
        filtrar_mesmo_mercado=(
            filtrar_mesmo_mercado
        ),
        filtrar_mesmo_esporte=(
            filtrar_mesmo_esporte
        ),
        filtrar_mesmo_campeonato=(
            filtrar_mesmo_campeonato
        ),
        apenas_rotulados=(
            apenas_rotulados
        ),
        excluir_propria_amostra=(
            excluir_propria_amostra
        ),
        remover_repetidos=(
            remover_repetidos
        ),
        **kwargs,
    )

    status_busca = _normalizar_texto(
        resultado_busca.get(
            "status",
        ),
        STATUS_SEM_RESULTADOS,
    ).upper()

    estatisticas = _obter_estatisticas(
        resultado_busca,
    )

    matches = _obter_matches(
        resultado_busca,
    )

    processing = _obter_processing(
        resultado_busca,
    )

    filtros = _obter_filters(
        resultado_busca,
    )

    total_casos = _normalizar_inteiro(
        estatisticas.get(
            "total_casos",
            len(
                matches,
            ),
        )
    )

    casos_rotulados = (
        _normalizar_inteiro(
            estatisticas.get(
                "casos_rotulados",
            )
        )
    )

    casos_sem_rotulo = (
        _normalizar_inteiro(
            estatisticas.get(
                "casos_sem_rotulo",
            )
        )
    )

    sobreviventes = _normalizar_inteiro(
        estatisticas.get(
            "sobreviventes",
        )
    )

    desaparecidos = _normalizar_inteiro(
        estatisticas.get(
            "desaparecidos",
        )
    )

    taxa_sobrevivencia_valor = (
        estatisticas.get(
            "taxa_sobrevivencia_percentual",
        )
    )

    taxa_sobrevivencia = (
        _limitar(
            _normalizar_numero(
                taxa_sobrevivencia_valor,
            )
        )
        if taxa_sobrevivencia_valor
        is not None
        else None
    )

    taxa_desaparecimento_valor = (
        estatisticas.get(
            "taxa_desaparecimento_percentual",
        )
    )

    taxa_desaparecimento = (
        _limitar(
            _normalizar_numero(
                taxa_desaparecimento_valor,
            )
        )
        if taxa_desaparecimento_valor
        is not None
        else None
    )

    tempo_medio_valor = (
        estatisticas.get(
            "tempo_medio_vida_minutos",
        )
    )

    tempo_medio_vida = (
        _normalizar_numero(
            tempo_medio_valor,
        )
        if tempo_medio_valor
        is not None
        else None
    )

    lucro_inicial_valor = (
        estatisticas.get(
            "lucro_inicial_medio_percentual",
        )
    )

    lucro_inicial_medio = (
        _normalizar_numero(
            lucro_inicial_valor,
        )
        if lucro_inicial_valor
        is not None
        else None
    )

    lucro_final_valor = (
        estatisticas.get(
            "lucro_final_medio_percentual",
        )
    )

    lucro_final_medio = (
        _normalizar_numero(
            lucro_final_valor,
        )
        if lucro_final_valor
        is not None
        else None
    )

    melhor_score = _obter_melhor_score(
        estatisticas,
        matches,
    )

    score_medio = _obter_score_medio(
        estatisticas,
        matches,
    )

    score_final = _calcular_score_historico(
        melhor_score=melhor_score,
        score_medio=score_medio,
        total_casos=total_casos,
        casos_rotulados=(
            casos_rotulados
        ),
        taxa_sobrevivencia=(
            taxa_sobrevivencia
        ),
    )

    classificacao = (
        _classificar_similaridade(
            score_final,
        )
    )

    confianca = _obter_confianca(
        total_casos=total_casos,
        casos_rotulados=(
            casos_rotulados
        ),
        melhor_score=melhor_score,
        score_medio=score_medio,
    )

    positive_factors = (
        _gerar_fatores_positivos(
            total_casos=total_casos,
            casos_rotulados=(
                casos_rotulados
            ),
            melhor_score=melhor_score,
            score_medio=score_medio,
            taxa_sobrevivencia=(
                taxa_sobrevivencia
            ),
            tempo_medio_vida=(
                tempo_medio_vida
            ),
            lucro_final_medio=(
                lucro_final_medio
            ),
        )
    )

    attention_factors = (
        _gerar_fatores_atencao(
            total_casos=total_casos,
            casos_rotulados=(
                casos_rotulados
            ),
            score_medio=score_medio,
            taxa_sobrevivencia=(
                taxa_sobrevivencia
            ),
            taxa_desaparecimento=(
                taxa_desaparecimento
            ),
            tempo_medio_vida=(
                tempo_medio_vida
            ),
        )
    )

    status = _obter_status(
        status_busca=status_busca,
        total_casos=total_casos,
        casos_rotulados=(
            casos_rotulados
        ),
    )

    return {
        "engine": "SIMILARITY_ENGINE",
        "engine_version": (
            SIMILARITY_ENGINE_VERSION
        ),
        "status": status,
        "score": _arredondar(
            score_final,
        ),
        "classification": classificacao,
        "confidence": confianca,
        "summary": _gerar_resumo(
            total_casos=total_casos,
            melhor_score=melhor_score,
            taxa_sobrevivencia=(
                taxa_sobrevivencia
            ),
        ),
        "metrics": {
            "similar_cases": total_casos,
            "labeled_cases": (
                casos_rotulados
            ),
            "unlabeled_cases": (
                casos_sem_rotulo
            ),
            "survived_cases": (
                sobreviventes
            ),
            "disappeared_cases": (
                desaparecidos
            ),
            "historical_survival_rate": (
                _arredondar(
                    taxa_sobrevivencia,
                )
                if taxa_sobrevivencia
                is not None
                else None
            ),
            "historical_disappearance_rate": (
                _arredondar(
                    taxa_desaparecimento,
                )
                if taxa_desaparecimento
                is not None
                else None
            ),
            "best_similarity_score": (
                _arredondar(
                    melhor_score,
                    4,
                )
            ),
            "average_similarity_score": (
                _arredondar(
                    score_medio,
                    4,
                )
            ),
            "average_survival_minutes": (
                _arredondar(
                    tempo_medio_vida,
                    4,
                )
                if tempo_medio_vida
                is not None
                else None
            ),
            "average_initial_profit": (
                _arredondar(
                    lucro_inicial_medio,
                    4,
                )
                if lucro_inicial_medio
                is not None
                else None
            ),
            "average_final_profit": (
                _arredondar(
                    lucro_final_medio,
                    4,
                )
                if lucro_final_medio
                is not None
                else None
            ),
        },
        "components": {
            "best_match": {
                "score": _arredondar(
                    melhor_score,
                ),
                "weight": 35.0,
            },
            "average_similarity": {
                "score": _arredondar(
                    score_medio,
                ),
                "weight": 25.0,
            },
            "historical_survival": {
                "score": (
                    _arredondar(
                        taxa_sobrevivencia,
                    )
                    if taxa_sobrevivencia
                    is not None
                    else 50.0
                ),
                "weight": 20.0,
            },
            "sample_volume": {
                "score": _arredondar(
                    _limitar(
                        total_casos
                        / 20
                        * 100,
                    )
                ),
                "weight": 10.0,
            },
            "label_quality": {
                "score": _arredondar(
                    _limitar(
                        (
                            casos_rotulados
                            / total_casos
                        )
                        * 100
                        if total_casos > 0
                        else 0.0
                    )
                ),
                "weight": 10.0,
            },
        },
        "positive_factors": (
            positive_factors
        ),
        "attention_factors": (
            attention_factors
        ),
        "top_matches": matches,
        "processing": processing,
        "filters": filtros,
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
            "metric": (
                metrica_normalizada
            ),
            "minimum_score": float(
                score_minimo,
            ),
            "top_k": top_k,
        },
        "disclaimer": (
            "O Similarity Score utiliza casos "
            "históricos matematicamente semelhantes. "
            "Resultados anteriores não garantem que "
            "a oportunidade atual terá o mesmo "
            "comportamento."
        ),
    }


def analisar_similaridade_segura(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o motor sem interromper o restante
    do sistema em caso de falha.
    """

    try:
        return analisar_similaridade(
            surebet,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do "
            "Similarity Engine."
        )

        return {
            "engine": (
                "SIMILARITY_ENGINE"
            ),
            "engine_version": (
                SIMILARITY_ENGINE_VERSION
            ),
            "status": STATUS_ERRO,
            "score": 0.0,
            "classification": (
                SIMILARIDADE_MUITO_BAIXA
            ),
            "confidence": "MUITO_BAIXA",
            "summary": (
                "Não foi possível concluir a "
                "análise de similaridade."
            ),
            "metrics": {
                "similar_cases": 0,
                "labeled_cases": 0,
                "survived_cases": 0,
                "disappeared_cases": 0,
            },
            "components": {},
            "positive_factors": [],
            "attention_factors": [
                "A análise de similaridade "
                "encontrou um erro."
            ],
            "top_matches": [],
            "processing": {},
            "filters": {},
            "erro": str(
                erro,
            ),
            "metadata": {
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
            },
        }


def executar_similarity_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Nome público alternativo para o Orchestrator.
    """

    return analisar_similaridade(
        surebet,
        **kwargs,
    )


def executar_similarity_engine_seguro(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Nome seguro alternativo para integrações.
    """

    return analisar_similaridade_segura(
        surebet,
        **kwargs,
    )


def obter_similarity_score(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> float:
    """
    Retorna somente o score consolidado.
    """

    resultado = analisar_similaridade(
        surebet,
        **kwargs,
    )

    return _normalizar_numero(
        resultado.get(
            "score",
        )
    )


def obter_taxa_historica_sobrevivencia(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> float | None:
    """
    Retorna apenas a taxa histórica de sobrevivência.
    """

    resultado = analisar_similaridade(
        surebet,
        **kwargs,
    )

    metrics = _normalizar_objeto(
        resultado.get(
            "metrics",
        )
    )

    valor = metrics.get(
        "historical_survival_rate",
    )

    if valor is None:
        return None

    return _normalizar_numero(
        valor,
    )


def enriquecer_com_similarity_engine(
    surebet: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Adiciona o resultado do Similarity Engine
    sem remover os dados existentes.
    """

    resultado = analisar_similaridade_segura(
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
        "similarity_engine": resultado,
        "similarity_engine_score": (
            resultado.get(
                "score",
                0.0,
            )
        ),
        "similarity_engine_classification": (
            resultado.get(
                "classification",
                SIMILARIDADE_MUITO_BAIXA,
            )
        ),
        "similarity_engine_confidence": (
            resultado.get(
                "confidence",
                "MUITO_BAIXA",
            )
        ),
        "historical_survival_rate": (
            metrics.get(
                "historical_survival_rate",
            )
        ),
        "similar_cases_count": (
            metrics.get(
                "similar_cases",
                0,
            )
        ),
    }