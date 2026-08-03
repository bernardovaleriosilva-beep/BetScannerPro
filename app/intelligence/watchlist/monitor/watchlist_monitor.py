from __future__ import annotations

import logging
import threading
import time
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Callable

from app.intelligence.engines.near_surebet_engine import (
    analisar_near_surebet_seguro,
)
from app.intelligence.watchlist.watchlist_engine import (
    WatchlistEngine,
    obter_watchlist_engine,
)
from app.intelligence.watchlist.watchlist_storage import (
    WatchlistStorage,
    obter_watchlist_storage,
)
from app.scanner.api_client import (
    obter_dados_api,
)


LOGGER = logging.getLogger(__name__)

WATCHLIST_MONITOR_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_PARCIAL = "PARCIAL"
STATUS_SEM_ITENS = "SEM_ITENS"
STATUS_ERRO = "ERRO"

EVENT_VIROU_SUREBET = "VIROU_SUREBET"
EVENT_SCORE_MELHOROU = "SCORE_MELHOROU"
EVENT_SCORE_PIOROU = "SCORE_PIOROU"
EVENT_CLASSIFICACAO_MELHOROU = "CLASSIFICACAO_MELHOROU"
EVENT_CLASSIFICACAO_PIOROU = "CLASSIFICACAO_PIOROU"
EVENT_PRIORIDADE_SUBIU = "PRIORIDADE_SUBIU"
EVENT_PRIORIDADE_CAIU = "PRIORIDADE_CAIU"


def _agora_iso() -> str:
    return datetime.now(
        timezone.utc,
    ).isoformat()


def _normalizar_texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    try:
        return float(
            valor,
        )

    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
    try:
        return max(
            0,
            int(
                float(
                    valor,
                )
            ),
        )

    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    if isinstance(
        valor,
        dict,
    ):
        return valor

    return {}


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _obter_id_jogo(
    jogo: dict[str, Any],
) -> Any:
    return jogo.get(
        "id",
        jogo.get(
            "evento_id",
            jogo.get(
                "event_id",
            ),
        ),
    )


def _criar_indice_jogos(
    jogos: list[Any],
) -> dict[str, dict[str, Any]]:
    """
    Cria um índice pelo identificador do jogo.
    """

    indice: dict[str, dict[str, Any]] = {}

    for jogo in jogos:
        if not isinstance(
            jogo,
            dict,
        ):
            continue

        jogo_id = _obter_id_jogo(
            jogo,
        )

        if jogo_id is None:
            continue

        indice[
            str(
                jogo_id,
            )
        ] = jogo

    return indice


def _contar_eventos(
    resultados: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Conta os principais tipos de evento do ciclo.
    """

    contagem = {
        EVENT_VIROU_SUREBET: 0,
        EVENT_SCORE_MELHOROU: 0,
        EVENT_SCORE_PIOROU: 0,
        EVENT_CLASSIFICACAO_MELHOROU: 0,
        EVENT_CLASSIFICACAO_PIOROU: 0,
        EVENT_PRIORIDADE_SUBIU: 0,
        EVENT_PRIORIDADE_CAIU: 0,
    }

    for resultado in resultados:
        for evento in _normalizar_lista(
            resultado.get(
                "events",
            )
        ):
            if not isinstance(
                evento,
                dict,
            ):
                continue

            nome = _normalizar_texto(
                evento.get(
                    "event",
                ),
                "",
            ).upper()

            if nome in contagem:
                contagem[
                    nome
                ] += 1

    return contagem


class WatchlistMonitor:
    """
    Reavalia periodicamente os itens ativos da
    Watchlist usando dados atualizados da API.

    Fluxo:

    1. Lista os itens ativos.
    2. Busca os jogos atuais uma única vez.
    3. Localiza cada jogo pelo identificador.
    4. Executa novamente o Near Surebet Engine.
    5. Envia o resultado ao Watchlist Engine.
    6. Consolida eventos e conversões.
    """

    version = WATCHLIST_MONITOR_VERSION

    def __init__(
        self,
        *,
        fonte_jogos: Callable[[], list[Any]] | None = None,
        storage: WatchlistStorage | None = None,
        watchlist_engine: WatchlistEngine | None = None,
        mercado_padrao: str = "h2h",
        score_minimo_monitoramento: float = 40.0,
        desativar_ausentes: bool = False,
    ) -> None:
        self.fonte_jogos = (
            fonte_jogos
            if fonte_jogos is not None
            else obter_dados_api
        )

        if not callable(
            self.fonte_jogos,
        ):
            raise TypeError(
                "fonte_jogos deve ser uma função."
            )

        self.storage = (
            storage
            if storage is not None
            else obter_watchlist_storage()
        )

        self.watchlist_engine = (
            watchlist_engine
            if watchlist_engine is not None
            else obter_watchlist_engine()
        )

        self.mercado_padrao = _normalizar_texto(
            mercado_padrao,
            "h2h",
        )

        self.score_minimo_monitoramento = max(
            0.0,
            min(
                100.0,
                _normalizar_numero(
                    score_minimo_monitoramento,
                    40.0,
                ),
            ),
        )

        self.desativar_ausentes = bool(
            desativar_ausentes
        )

        self._lock = threading.RLock()
        self._execution_lock = threading.Lock()

        self._total_cycles = 0
        self._total_items_received = 0
        self._total_items_processed = 0
        self._total_items_missing = 0
        self._total_items_deactivated = 0
        self._total_converted = 0
        self._total_errors = 0

        self._last_execution_at: str | None = None
        self._last_duration_ms = 0.0
        self._last_result: dict[str, Any] | None = None
        self._last_error: str | None = None

    def _buscar_jogos(
        self,
    ) -> list[Any]:
        resultado = self.fonte_jogos()

        if resultado is None:
            return []

        if not isinstance(
            resultado,
            list,
        ):
            raise TypeError(
                "A fonte de jogos deve retornar uma lista."
            )

        return resultado

    def _desativar_item_ausente(
        self,
        item: dict[str, Any],
    ) -> dict[str, Any]:
        chave = _normalizar_texto(
            item.get(
                "key",
            ),
            "",
        )

        if not chave:
            return {
                "status": STATUS_ERRO,
                "deactivated": False,
                "error": (
                    "O item não possui uma chave válida."
                ),
            }

        return self.storage.desativar(
            chave,
            reason=(
                "O jogo não foi encontrado na atualização "
                "mais recente da fonte."
            ),
        )

    def executar_ciclo(
        self,
    ) -> dict[str, Any]:
        """
        Executa uma atualização completa da Watchlist.
        """

        if not self._execution_lock.acquire(
            blocking=False,
        ):
            return {
                "monitor": "WATCHLIST_MONITOR",
                "version": self.version,
                "status": "CICLO_IGNORADO",
                "executed": False,
                "message": (
                    "Já existe um ciclo de monitoramento "
                    "em execução."
                ),
            }

        inicio = time.perf_counter()

        try:
            itens_ativos = self.storage.ativos()

            with self._lock:
                self._total_cycles += 1
                self._total_items_received += len(
                    itens_ativos,
                )
                self._last_execution_at = _agora_iso()
                self._last_error = None

            if not itens_ativos:
                duracao_ms = (
                    time.perf_counter()
                    - inicio
                ) * 1000

                resultado_vazio = {
                    "monitor": "WATCHLIST_MONITOR",
                    "version": self.version,
                    "status": STATUS_SEM_ITENS,
                    "executed": True,
                    "generated_at": _agora_iso(),
                    "duration_ms": round(
                        duracao_ms,
                        4,
                    ),
                    "total_active_items": 0,
                    "total_games_received": 0,
                    "total_processed": 0,
                    "total_missing": 0,
                    "total_deactivated": 0,
                    "total_errors": 0,
                    "total_converted_to_surebet": 0,
                    "event_counts": {},
                    "items": [],
                    "conversions": [],
                }

                with self._lock:
                    self._last_duration_ms = round(
                        duracao_ms,
                        4,
                    )
                    self._last_result = deepcopy(
                        resultado_vazio,
                    )

                return resultado_vazio

            jogos = self._buscar_jogos()
            indice_jogos = _criar_indice_jogos(
                jogos,
            )

            resultados: list[
                dict[str, Any]
            ] = []

            conversoes: list[
                dict[str, Any]
            ] = []

            total_ausentes = 0
            total_desativados = 0
            total_erros = 0
            total_processados = 0

            for indice, item in enumerate(
                itens_ativos,
            ):
                jogo_id = item.get(
                    "jogo_id",
                )

                jogo = indice_jogos.get(
                    str(
                        jogo_id,
                    )
                )

                if jogo is None:
                    total_ausentes += 1

                    item_ausente = {
                        "watchlist_index": indice,
                        "key": item.get(
                            "key",
                        ),
                        "jogo_id": jogo_id,
                        "status": "JOGO_NAO_ENCONTRADO",
                        "processed": False,
                        "deactivated": False,
                        "events": [],
                    }

                    if self.desativar_ausentes:
                        desativacao = (
                            self._desativar_item_ausente(
                                item,
                            )
                        )

                        item_ausente[
                            "deactivated"
                        ] = bool(
                            desativacao.get(
                                "deactivated",
                                False,
                            )
                        )

                        item_ausente[
                            "deactivation_result"
                        ] = desativacao

                        if item_ausente[
                            "deactivated"
                        ]:
                            total_desativados += 1

                    resultados.append(
                        item_ausente,
                    )

                    continue

                mercado = _normalizar_texto(
                    item.get(
                        "mercado",
                    ),
                    self.mercado_padrao,
                )

                near_result = (
                    analisar_near_surebet_seguro(
                        jogo,
                        mercado=mercado,
                        score_minimo_monitoramento=(
                            self.score_minimo_monitoramento
                        ),
                    )
                )

                watchlist_result = (
                    self.watchlist_engine
                    .processar_seguro(
                        near_result,
                    )
                )

                total_processados += 1

                if (
                    watchlist_result.get(
                        "status",
                    )
                    == STATUS_ERRO
                ):
                    total_erros += 1

                resultado_item = {
                    "watchlist_index": indice,
                    "key": item.get(
                        "key",
                    ),
                    "jogo_id": jogo_id,
                    "status": watchlist_result.get(
                        "status",
                    ),
                    "processed": True,
                    "near_result": near_result,
                    "watchlist_result": (
                        watchlist_result
                    ),
                    "events": deepcopy(
                        _normalizar_lista(
                            watchlist_result.get(
                                "events",
                            )
                        )
                    ),
                }

                resultados.append(
                    resultado_item,
                )

                if any(
                    _normalizar_texto(
                        evento.get(
                            "event",
                        ),
                        "",
                    ).upper()
                    == EVENT_VIROU_SUREBET
                    for evento in _normalizar_lista(
                        watchlist_result.get(
                            "events",
                        )
                    )
                    if isinstance(
                        evento,
                        dict,
                    )
                ):
                    conversoes.append(
                        {
                            "key": item.get(
                                "key",
                            ),
                            "jogo_id": jogo_id,
                            "mandante": (
                                near_result.get(
                                    "metadata",
                                    {},
                                ).get(
                                    "mandante",
                                )
                            ),
                            "visitante": (
                                near_result.get(
                                    "metadata",
                                    {},
                                ).get(
                                    "visitante",
                                )
                            ),
                            "mercado": mercado,
                            "near_result": (
                                near_result
                            ),
                            "watchlist_result": (
                                watchlist_result
                            ),
                        }
                    )

            eventos_watchlist = [
                {
                    "events": item.get(
                        "events",
                        [],
                    )
                }
                for item in resultados
                if item.get(
                    "processed",
                    False,
                )
            ]

            contagem_eventos = _contar_eventos(
                eventos_watchlist,
            )

            duracao_ms = (
                time.perf_counter()
                - inicio
            ) * 1000

            if total_erros > 0:
                status = STATUS_PARCIAL
            else:
                status = STATUS_OK

            resultado_ciclo = {
                "monitor": "WATCHLIST_MONITOR",
                "version": self.version,
                "status": status,
                "executed": True,
                "generated_at": _agora_iso(),
                "duration_ms": round(
                    duracao_ms,
                    4,
                ),
                "total_active_items": len(
                    itens_ativos,
                ),
                "total_games_received": len(
                    jogos,
                ),
                "total_processed": total_processados,
                "total_missing": total_ausentes,
                "total_deactivated": total_desativados,
                "total_errors": total_erros,
                "total_converted_to_surebet": len(
                    conversoes,
                ),
                "event_counts": contagem_eventos,
                "items": resultados,
                "conversions": conversoes,
                "watchlist_storage": (
                    self.storage.stats()
                ),
                "watchlist_engine": (
                    self.watchlist_engine.stats()
                ),
            }

            with self._lock:
                self._total_items_processed += (
                    total_processados
                )
                self._total_items_missing += (
                    total_ausentes
                )
                self._total_items_deactivated += (
                    total_desativados
                )
                self._total_converted += len(
                    conversoes,
                )
                self._total_errors += total_erros
                self._last_duration_ms = round(
                    duracao_ms,
                    4,
                )
                self._last_result = deepcopy(
                    resultado_ciclo,
                )

            return resultado_ciclo

        except Exception as erro:
            duracao_ms = (
                time.perf_counter()
                - inicio
            ) * 1000

            LOGGER.exception(
                "Erro durante o ciclo do "
                "Watchlist Monitor."
            )

            with self._lock:
                self._total_errors += 1
                self._last_error = str(
                    erro,
                )
                self._last_duration_ms = round(
                    duracao_ms,
                    4,
                )

            return {
                "monitor": "WATCHLIST_MONITOR",
                "version": self.version,
                "status": STATUS_ERRO,
                "executed": False,
                "generated_at": _agora_iso(),
                "duration_ms": round(
                    duracao_ms,
                    4,
                ),
                "error": str(
                    erro,
                ),
            }

        finally:
            self._execution_lock.release()

    def ultimo_resultado(
        self,
    ) -> dict[str, Any] | None:
        with self._lock:
            return deepcopy(
                self._last_result,
            )

    def stats(
        self,
    ) -> dict[str, Any]:
        with self._lock:
            return {
                "version": self.version,
                "configuration": {
                    "mercado_padrao": (
                        self.mercado_padrao
                    ),
                    "score_minimo_monitoramento": (
                        self.score_minimo_monitoramento
                    ),
                    "desativar_ausentes": (
                        self.desativar_ausentes
                    ),
                },
                "statistics": {
                    "total_cycles": (
                        self._total_cycles
                    ),
                    "total_items_received": (
                        self._total_items_received
                    ),
                    "total_items_processed": (
                        self._total_items_processed
                    ),
                    "total_items_missing": (
                        self._total_items_missing
                    ),
                    "total_items_deactivated": (
                        self._total_items_deactivated
                    ),
                    "total_converted_to_surebet": (
                        self._total_converted
                    ),
                    "total_errors": (
                        self._total_errors
                    ),
                    "last_duration_ms": (
                        self._last_duration_ms
                    ),
                },
                "timestamps": {
                    "last_execution_at": (
                        self._last_execution_at
                    ),
                },
                "last_error": self._last_error,
                "last_status": (
                    self._last_result.get(
                        "status",
                    )
                    if isinstance(
                        self._last_result,
                        dict,
                    )
                    else None
                ),
            }


_WATCHLIST_MONITOR = WatchlistMonitor()


def obter_watchlist_monitor(
) -> WatchlistMonitor:
    return _WATCHLIST_MONITOR


def executar_ciclo_watchlist_monitor(
) -> dict[str, Any]:
    return (
        _WATCHLIST_MONITOR
        .executar_ciclo()
    )


def obter_status_watchlist_monitor(
) -> dict[str, Any]:
    return _WATCHLIST_MONITOR.stats()


def obter_ultimo_resultado_watchlist_monitor(
) -> dict[str, Any] | None:
    return (
        _WATCHLIST_MONITOR
        .ultimo_resultado()
    )