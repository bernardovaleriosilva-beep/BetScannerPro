from __future__ import annotations

import logging
import math
import time
from concurrent.futures import (
    Future,
    ThreadPoolExecutor,
    as_completed,
)
from datetime import datetime, timezone
from typing import Any, Iterable

from app.intelligence.orchestrator import (
    executar_orchestrator,
)


LOGGER = logging.getLogger(__name__)

BATCH_ORCHESTRATOR_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_PARCIAL = "PARCIAL"
STATUS_ERRO = "ERRO"
STATUS_SEM_DADOS = "SEM_DADOS"

PRIORITY_ORDER: dict[str, int] = {
    "CRITICA": 5,
    "URGENTE": 4,
    "ALTA": 3,
    "NORMAL": 2,
    "BAIXA": 1,
    "SEM_DADOS": 0,
}

DECISION_ORDER: dict[str, int] = {
    "ENTRAR_AGORA": 4,
    "OBSERVAR": 3,
    "AGUARDAR": 2,
    "DESCARTAR": 1,
    "SEM_DADOS": 0,
}


def _agora_iso() -> str:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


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


def _limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro do intervalo informado.
    """

    numero = _normalizar_numero(
        valor,
    )

    return max(
        minimo,
        min(
            maximo,
            numero,
        ),
    )


def _obter_resumo_executivo(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resumo executivo do Orchestrator.
    """

    return _normalizar_objeto(
        resultado.get(
            "executive_summary",
        )
    )


def _obter_execucao(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém os metadados de execução.
    """

    return _normalizar_objeto(
        resultado.get(
            "execution",
        )
    )


def _obter_cache(
    resultado: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém os dados de cache do resultado.
    """

    execucao = _obter_execucao(
        resultado,
    )

    return _normalizar_objeto(
        execucao.get(
            "cache",
        )
    )


def _normalizar_surebets(
    surebets: Iterable[Any],
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """
    Separa surebets válidas e registros inválidos.
    """

    validas: list[dict[str, Any]] = []
    invalidas: list[dict[str, Any]] = []

    for indice, item in enumerate(
        surebets,
    ):
        if isinstance(
            item,
            dict,
        ):
            validas.append(
                {
                    "batch_index": indice,
                    "surebet": item,
                }
            )

        else:
            invalidas.append(
                {
                    "batch_index": indice,
                    "status": STATUS_ERRO,
                    "erro": (
                        "A surebet deve ser um dicionário."
                    ),
                    "tipo_recebido": type(
                        item,
                    ).__name__,
                }
            )

    return (
        validas,
        invalidas,
    )


def _executar_item(
    *,
    batch_index: int,
    surebet: dict[str, Any],
    forcar_recalculo: bool,
    similarity_kwargs: dict[str, Any] | None,
    usar_cache: bool,
) -> dict[str, Any]:
    """
    Executa uma surebet de forma isolada.
    """

    inicio = time.perf_counter()

    try:
        resultado = executar_orchestrator(
            surebet,
            forcar_recalculo=(
                forcar_recalculo
            ),
            similarity_kwargs=(
                similarity_kwargs
            ),
            usar_cache=usar_cache,
        )

        duracao_ms = (
            time.perf_counter()
            - inicio
        ) * 1000

        summary = _obter_resumo_executivo(
            resultado,
        )

        cache = _obter_cache(
            resultado,
        )

        return {
            "batch_index": batch_index,
            "status": _normalizar_texto(
                resultado.get(
                    "status",
                ),
                STATUS_SEM_DADOS,
            ).upper(),
            "success": (
                _normalizar_texto(
                    resultado.get(
                        "status",
                    ),
                    "",
                ).upper()
                != STATUS_ERRO
            ),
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
            "decision": _normalizar_texto(
                resultado.get(
                    "decision",
                    summary.get(
                        "decision",
                    ),
                ),
                "SEM_DADOS",
            ).upper(),
            "priority": _normalizar_texto(
                resultado.get(
                    "priority",
                    summary.get(
                        "priority",
                    ),
                ),
                "SEM_DADOS",
            ).upper(),
            "confidence": _normalizar_texto(
                resultado.get(
                    "confidence",
                    summary.get(
                        "confidence",
                    ),
                ),
                "SEM_DADOS",
            ).upper(),
            "overall_score": _arredondar(
                resultado.get(
                    "overall_score",
                    summary.get(
                        "overall_score",
                        0.0,
                    ),
                )
            ),
            "prediction_score": _arredondar(
                summary.get(
                    "prediction_score",
                    0.0,
                )
            ),
            "survival_probability": (
                _arredondar(
                    summary.get(
                        "survival_probability",
                        0.0,
                    )
                )
            ),
            "expected_profit_percent": (
                _arredondar(
                    summary.get(
                        "expected_profit_percent",
                        0.0,
                    ),
                    4,
                )
            ),
            "estimated_lifetime_minutes": (
                _arredondar(
                    summary.get(
                        "estimated_lifetime_minutes",
                        0.0,
                    ),
                    4,
                )
            ),
            "recommended_stake_percent": (
                _arredondar(
                    summary.get(
                        "recommended_stake_percent",
                        0.0,
                    )
                )
            ),
            "cache_hit": bool(
                cache.get(
                    "hit",
                    False,
                )
            ),
            "duration_ms": _arredondar(
                duracao_ms,
                4,
            ),
            "result": resultado,
        }

    except Exception as erro:
        duracao_ms = (
            time.perf_counter()
            - inicio
        ) * 1000

        LOGGER.exception(
            "Erro ao processar surebet no "
            "Batch Orchestrator."
        )

        return {
            "batch_index": batch_index,
            "status": STATUS_ERRO,
            "success": False,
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
            "decision": "SEM_DADOS",
            "priority": "SEM_DADOS",
            "confidence": "SEM_DADOS",
            "overall_score": 0.0,
            "prediction_score": 0.0,
            "survival_probability": 0.0,
            "expected_profit_percent": 0.0,
            "estimated_lifetime_minutes": 0.0,
            "recommended_stake_percent": 0.0,
            "cache_hit": False,
            "duration_ms": _arredondar(
                duracao_ms,
                4,
            ),
            "erro": str(
                erro,
            ),
            "result": {},
        }


def _ordenar_itens(
    itens: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Ordena os resultados por prioridade, decisão,
    score e lucro esperado.
    """

    return sorted(
        itens,
        key=lambda item: (
            PRIORITY_ORDER.get(
                _normalizar_texto(
                    item.get(
                        "priority",
                    ),
                    "SEM_DADOS",
                ).upper(),
                0,
            ),
            DECISION_ORDER.get(
                _normalizar_texto(
                    item.get(
                        "decision",
                    ),
                    "SEM_DADOS",
                ).upper(),
                0,
            ),
            _normalizar_numero(
                item.get(
                    "overall_score",
                )
            ),
            _normalizar_numero(
                item.get(
                    "expected_profit_percent",
                )
            ),
        ),
        reverse=True,
    )


def _contar_decisoes(
    itens: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Conta as decisões do lote.
    """

    contagem = {
        "ENTRAR_AGORA": 0,
        "OBSERVAR": 0,
        "AGUARDAR": 0,
        "DESCARTAR": 0,
        "SEM_DADOS": 0,
    }

    for item in itens:
        decisao = _normalizar_texto(
            item.get(
                "decision",
            ),
            "SEM_DADOS",
        ).upper()

        if decisao not in contagem:
            decisao = "SEM_DADOS"

        contagem[
            decisao
        ] += 1

    return contagem


def _contar_prioridades(
    itens: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Conta as prioridades do lote.
    """

    contagem = {
        "CRITICA": 0,
        "URGENTE": 0,
        "ALTA": 0,
        "NORMAL": 0,
        "BAIXA": 0,
        "SEM_DADOS": 0,
    }

    for item in itens:
        prioridade = _normalizar_texto(
            item.get(
                "priority",
            ),
            "SEM_DADOS",
        ).upper()

        if prioridade not in contagem:
            prioridade = "SEM_DADOS"

        contagem[
            prioridade
        ] += 1

    return contagem


def _calcular_estatisticas(
    itens: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Calcula estatísticas gerais do lote.
    """

    sucessos = [
        item
        for item in itens
        if item.get(
            "success",
            False,
        )
    ]

    total = len(
        itens,
    )

    total_sucessos = len(
        sucessos,
    )

    total_erros = (
        total
        - total_sucessos
    )

    scores = [
        _normalizar_numero(
            item.get(
                "overall_score",
            )
        )
        for item in sucessos
    ]

    lucros = [
        _normalizar_numero(
            item.get(
                "expected_profit_percent",
            )
        )
        for item in sucessos
    ]

    sobrevivencias = [
        _normalizar_numero(
            item.get(
                "survival_probability",
            )
        )
        for item in sucessos
    ]

    duracoes = [
        _normalizar_numero(
            item.get(
                "duration_ms",
            )
        )
        for item in itens
    ]

    cache_hits = sum(
        1
        for item in itens
        if item.get(
            "cache_hit",
            False,
        )
    )

    return {
        "total_processed": total,
        "total_success": total_sucessos,
        "total_errors": total_erros,
        "success_rate_percent": (
            _arredondar(
                (
                    total_sucessos
                    / total
                    * 100
                )
                if total
                else 0.0
            )
        ),
        "average_score": (
            _arredondar(
                sum(
                    scores,
                )
                / len(
                    scores,
                )
                if scores
                else 0.0
            )
        ),
        "highest_score": (
            _arredondar(
                max(
                    scores,
                )
                if scores
                else 0.0
            )
        ),
        "lowest_score": (
            _arredondar(
                min(
                    scores,
                )
                if scores
                else 0.0
            )
        ),
        "average_expected_profit_percent": (
            _arredondar(
                sum(
                    lucros,
                )
                / len(
                    lucros,
                )
                if lucros
                else 0.0,
                4,
            )
        ),
        "average_survival_probability": (
            _arredondar(
                sum(
                    sobrevivencias,
                )
                / len(
                    sobrevivencias,
                )
                if sobrevivencias
                else 0.0
            )
        ),
        "average_item_duration_ms": (
            _arredondar(
                sum(
                    duracoes,
                )
                / len(
                    duracoes,
                )
                if duracoes
                else 0.0,
                4,
            )
        ),
        "cache_hits": cache_hits,
        "cache_misses": (
            total
            - cache_hits
        ),
        "cache_hit_rate_percent": (
            _arredondar(
                (
                    cache_hits
                    / total
                    * 100
                )
                if total
                else 0.0
            )
        ),
        "decisions": _contar_decisoes(
            itens,
        ),
        "priorities": _contar_prioridades(
            itens,
        ),
    }


def _definir_status_lote(
    *,
    total_processados: int,
    total_sucessos: int,
    total_erros: int,
) -> str:
    """
    Define o status geral do lote.
    """

    if total_processados <= 0:
        return STATUS_SEM_DADOS

    if total_erros <= 0:
        return STATUS_OK

    if total_sucessos <= 0:
        return STATUS_ERRO

    return STATUS_PARCIAL


def executar_orchestrator_lote(
    surebets: list[Any],
    *,
    paralelo: bool = True,
    max_workers: int = 8,
    forcar_recalculo: bool = False,
    similarity_kwargs: dict[str, Any] | None = None,
    usar_cache: bool = True,
    ordenar_resultados: bool = True,
    incluir_resultado_completo: bool = True,
) -> dict[str, Any]:
    """
    Executa o AI Orchestrator para várias surebets.

    O processamento pode ser sequencial ou paralelo.
    Erros individuais não interrompem o lote.
    """

    if not isinstance(
        surebets,
        list,
    ):
        raise TypeError(
            "surebets deve ser uma lista."
        )

    inicio = time.perf_counter()
    iniciado_em = _agora_iso()

    validas, invalidas = _normalizar_surebets(
        surebets,
    )

    resultados: list[dict[str, Any]] = []

    workers = max(
        1,
        min(
            32,
            _normalizar_inteiro(
                max_workers,
                8,
            ),
        ),
    )

    if (
        paralelo
        and len(
            validas,
        )
        > 1
    ):
        with ThreadPoolExecutor(
            max_workers=workers,
            thread_name_prefix="ai-batch",
        ) as executor:
            futuros: dict[
                Future[dict[str, Any]],
                int,
            ] = {}

            for item in validas:
                futuro = executor.submit(
                    _executar_item,
                    batch_index=item[
                        "batch_index"
                    ],
                    surebet=item[
                        "surebet"
                    ],
                    forcar_recalculo=(
                        forcar_recalculo
                    ),
                    similarity_kwargs=(
                        similarity_kwargs
                    ),
                    usar_cache=usar_cache,
                )

                futuros[
                    futuro
                ] = item[
                    "batch_index"
                ]

            for futuro in as_completed(
                futuros,
            ):
                try:
                    resultados.append(
                        futuro.result()
                    )

                except Exception as erro:
                    indice = futuros[
                        futuro
                    ]

                    resultados.append(
                        {
                            "batch_index": indice,
                            "status": STATUS_ERRO,
                            "success": False,
                            "decision": "SEM_DADOS",
                            "priority": "SEM_DADOS",
                            "confidence": "SEM_DADOS",
                            "overall_score": 0.0,
                            "prediction_score": 0.0,
                            "survival_probability": 0.0,
                            "expected_profit_percent": 0.0,
                            "estimated_lifetime_minutes": 0.0,
                            "recommended_stake_percent": 0.0,
                            "cache_hit": False,
                            "duration_ms": 0.0,
                            "erro": str(
                                erro,
                            ),
                            "result": {},
                        }
                    )

    else:
        for item in validas:
            resultados.append(
                _executar_item(
                    batch_index=item[
                        "batch_index"
                    ],
                    surebet=item[
                        "surebet"
                    ],
                    forcar_recalculo=(
                        forcar_recalculo
                    ),
                    similarity_kwargs=(
                        similarity_kwargs
                    ),
                    usar_cache=usar_cache,
                )
            )

    for item in invalidas:
        resultados.append(
            {
                "batch_index": item[
                    "batch_index"
                ],
                "status": STATUS_ERRO,
                "success": False,
                "surebet_id": None,
                "jogo_id": None,
                "mercado": "SEM_DADOS",
                "decision": "SEM_DADOS",
                "priority": "SEM_DADOS",
                "confidence": "SEM_DADOS",
                "overall_score": 0.0,
                "prediction_score": 0.0,
                "survival_probability": 0.0,
                "expected_profit_percent": 0.0,
                "estimated_lifetime_minutes": 0.0,
                "recommended_stake_percent": 0.0,
                "cache_hit": False,
                "duration_ms": 0.0,
                "erro": item[
                    "erro"
                ],
                "tipo_recebido": item[
                    "tipo_recebido"
                ],
                "result": {},
            }
        )

    if ordenar_resultados:
        resultados = _ordenar_itens(
            resultados,
        )

    else:
        resultados.sort(
            key=lambda item: _normalizar_inteiro(
                item.get(
                    "batch_index",
                )
            )
        )

    if not incluir_resultado_completo:
        for item in resultados:
            item.pop(
                "result",
                None,
            )

    estatisticas = _calcular_estatisticas(
        resultados,
    )

    duracao_total_ms = (
        time.perf_counter()
        - inicio
    ) * 1000

    status = _definir_status_lote(
        total_processados=(
            estatisticas[
                "total_processed"
            ]
        ),
        total_sucessos=(
            estatisticas[
                "total_success"
            ]
        ),
        total_erros=(
            estatisticas[
                "total_errors"
            ]
        ),
    )

    return {
        "batch_orchestrator": (
            "AI_BATCH_ORCHESTRATOR"
        ),
        "version": (
            BATCH_ORCHESTRATOR_VERSION
        ),
        "status": status,
        "generated_at": _agora_iso(),
        "total_received": len(
            surebets,
        ),
        "total_valid": len(
            validas,
        ),
        "total_invalid": len(
            invalidas,
        ),
        "statistics": estatisticas,
        "items": resultados,
        "execution": {
            "started_at": iniciado_em,
            "finished_at": _agora_iso(),
            "duration_ms": _arredondar(
                duracao_total_ms,
                4,
            ),
            "parallel": bool(
                paralelo
            ),
            "max_workers": workers,
            "forced_recalculation": bool(
                forcar_recalculo
            ),
            "cache_enabled": bool(
                usar_cache
            ),
            "sorted_results": bool(
                ordenar_resultados
            ),
            "included_full_result": bool(
                incluir_resultado_completo
            ),
            "similarity_config": (
                similarity_kwargs
                or {}
            ),
        },
        "disclaimer": (
            "O Batch Orchestrator consolida análises "
            "heurísticas, históricas e de Machine "
            "Learning para múltiplas oportunidades. "
            "As recomendações não garantem lucro, "
            "aceitação das apostas ou permanência "
            "das odds."
        ),
    }


def executar_orchestrator_lote_seguro(
    surebets: list[Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o lote sem propagar falhas inesperadas.
    """

    try:
        return executar_orchestrator_lote(
            surebets,
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do "
            "Batch Orchestrator."
        )

        return {
            "batch_orchestrator": (
                "AI_BATCH_ORCHESTRATOR"
            ),
            "version": (
                BATCH_ORCHESTRATOR_VERSION
            ),
            "status": STATUS_ERRO,
            "generated_at": _agora_iso(),
            "total_received": (
                len(
                    surebets,
                )
                if isinstance(
                    surebets,
                    list,
                )
                else 0
            ),
            "total_valid": 0,
            "total_invalid": 0,
            "statistics": {
                "total_processed": 0,
                "total_success": 0,
                "total_errors": 1,
                "success_rate_percent": 0.0,
                "decisions": {},
                "priorities": {},
            },
            "items": [],
            "execution": {},
            "erro": str(
                erro,
            ),
        }


def analisar_lote_com_ia(
    surebets: list[Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Alias público em português.
    """

    return executar_orchestrator_lote(
        surebets,
        **kwargs,
    )


def analisar_lote_com_ia_seguro(
    surebets: list[Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Alias seguro em português.
    """

    return executar_orchestrator_lote_seguro(
        surebets,
        **kwargs,
    )


class AIBatchOrchestrator:
    """
    Interface orientada a objetos para processamento
    de múltiplas surebets.
    """

    version = BATCH_ORCHESTRATOR_VERSION

    def __init__(
        self,
        *,
        paralelo: bool = True,
        max_workers: int = 8,
        usar_cache: bool = True,
        similarity_kwargs: (
            dict[str, Any] | None
        ) = None,
        safe_mode: bool = True,
    ) -> None:
        self.paralelo = bool(
            paralelo
        )

        self.max_workers = max(
            1,
            min(
                32,
                _normalizar_inteiro(
                    max_workers,
                    8,
                ),
            ),
        )

        self.usar_cache = bool(
            usar_cache
        )

        self.similarity_kwargs = (
            similarity_kwargs
            or {}
        )

        self.safe_mode = bool(
            safe_mode
        )

    def analyze(
        self,
        surebets: list[Any],
        *,
        force_recalculation: bool = False,
        sort_results: bool = True,
        include_full_result: bool = True,
    ) -> dict[str, Any]:
        """
        Executa a análise do lote.
        """

        funcao = (
            executar_orchestrator_lote_seguro
            if self.safe_mode
            else executar_orchestrator_lote
        )

        return funcao(
            surebets,
            paralelo=self.paralelo,
            max_workers=self.max_workers,
            forcar_recalculo=(
                force_recalculation
            ),
            similarity_kwargs=(
                self.similarity_kwargs
            ),
            usar_cache=self.usar_cache,
            ordenar_resultados=(
                sort_results
            ),
            incluir_resultado_completo=(
                include_full_result
            ),
        )