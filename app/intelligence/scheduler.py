from __future__ import annotations

import logging
import threading
import time
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Callable

from app.intelligence.alert_deduplicator import (
    processar_alertas_antispam,
)
from app.intelligence.alert_engine import (
    analisar_alertas_lote,
)
from app.intelligence.alert_dispatcher import (
    dispatch_alertas,
)
from app.intelligence.batch_orchestrator import (
    executar_orchestrator_lote_seguro,
)
from app.intelligence.promotion.auto_promotion_engine import (
    AutoPromotionEngine,
    obter_auto_promotion_engine,
)
from app.intelligence.watchlist.monitor.watchlist_monitor import (
    WatchlistMonitor,
    obter_watchlist_monitor,
)


LOGGER = logging.getLogger(__name__)

SCHEDULER_VERSION = "1.4.0"

STATUS_OK = "OK"
STATUS_PARADO = "PARADO"
STATUS_EXECUTANDO = "EXECUTANDO"
STATUS_AGUARDANDO = "AGUARDANDO"
STATUS_ERRO = "ERRO"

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
    Converte um valor em float.
    """

    try:
        return float(valor)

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


def _remover_resultados_completos(
    batch_result: dict[str, Any],
) -> dict[str, Any]:
    """
    Remove o campo result de cada item do lote antes
    de expor a resposta pública do Scheduler.
    """

    resultado = deepcopy(
        batch_result,
    )

    for item in _normalizar_lista(
        resultado.get(
            "items",
        )
    ):
        if isinstance(
            item,
            dict,
        ):
            item.pop(
                "result",
                None,
            )

    execucao = _normalizar_objeto(
        resultado.get(
            "execution",
        )
    )

    execucao[
        "included_full_result"
    ] = False

    resultado[
        "execution"
    ] = execucao

    return resultado


def _extrair_alertas_liberados(
    dedup_result: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extrai apenas os alertas efetivamente liberados
    pelo deduplicador.
    """

    alertas: list[dict[str, Any]] = []

    for item in _normalizar_lista(
        dedup_result.get(
            "emitted",
        )
    ):
        item_obj = _normalizar_objeto(
            item,
        )

        alerta = _normalizar_objeto(
            item_obj.get(
                "alert",
            )
        )

        if alerta:
            alerta_publico = deepcopy(
                alerta,
            )

            alerta_publico[
                "deduplication"
            ] = {
                "status": item_obj.get(
                    "status",
                ),
                "reason": item_obj.get(
                    "reason",
                ),
                "release_reasons": item_obj.get(
                    "release_reasons",
                    [],
                ),
                "key": item_obj.get(
                    "key",
                ),
            }

            alertas.append(
                alerta_publico,
            )

    return alertas


class AIScheduler:
    """
    Scheduler responsável por:

    - buscar surebets;
    - executar o Batch Orchestrator;
    - gerar alertas;
    - aplicar deduplicação e anti-spam;
    - manter estatísticas acumuladas;
    - executar ciclos automáticos em thread.
    """

    version = SCHEDULER_VERSION

    def __init__(
        self,
        *,
        fonte_surebets: Callable[[], list[Any]],
        intervalo_segundos: float = 10.0,
        paralelo: bool = True,
        max_workers: int = 8,
        usar_cache: bool = True,
        similarity_kwargs: dict[str, Any] | None = None,
        incluir_resultado_completo: bool = False,
        executar_imediatamente: bool = True,
        alertas_habilitados: bool = True,
        minimum_alert_score: float = 50.0,
        alert_channels: list[str] | None = None,
        somente_alertas_ativos: bool = True,
        antispam_habilitado: bool = True,
        dispatcher_habilitado: bool = True,
        watchlist_habilitada: bool = True,
        watchlist_monitor: WatchlistMonitor | None = None,
        auto_promotion_engine: AutoPromotionEngine | None = None,
    ) -> None:
        if not callable(
            fonte_surebets,
        ):
            raise TypeError(
                "fonte_surebets deve ser uma função."
            )

        self.fonte_surebets = fonte_surebets

        self.intervalo_segundos = max(
            1.0,
            _normalizar_numero(
                intervalo_segundos,
                10.0,
            ),
        )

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

        self.incluir_resultado_completo = bool(
            incluir_resultado_completo
        )

        self.executar_imediatamente = bool(
            executar_imediatamente
        )

        self.alertas_habilitados = bool(
            alertas_habilitados
        )

        self.minimum_alert_score = max(
            0.0,
            min(
                100.0,
                _normalizar_numero(
                    minimum_alert_score,
                    50.0,
                ),
            ),
        )

        self.alert_channels = [
            str(
                canal,
            ).strip().lower()
            for canal in (
                alert_channels
                or []
            )
            if str(
                canal,
            ).strip()
        ]

        self.somente_alertas_ativos = bool(
            somente_alertas_ativos
        )

        self.antispam_habilitado = bool(
            antispam_habilitado
        )

        self.dispatcher_habilitado = bool(
            dispatcher_habilitado
        )

        self.watchlist_habilitada = bool(
            watchlist_habilitada
        )

        self.watchlist_monitor = (
            watchlist_monitor
            or obter_watchlist_monitor()
        )

        self.auto_promotion_engine = (
            auto_promotion_engine
            or obter_auto_promotion_engine()
        )

        self._lock = threading.RLock()
        self._execution_lock = threading.Lock()

        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        self._status = STATUS_PARADO

        self._ultimo_resultado: dict[str, Any] | None = None
        self._ultimos_alertas_brutos: dict[str, Any] | None = None
        self._ultimo_resultado_antispam: dict[str, Any] | None = None
        self._ultimo_resultado_dispatch: dict[str, Any] | None = None
        self._ultimo_resultado_watchlist: dict[str, Any] | None = None
        self._ultimo_resultado_auto_promotion: dict[str, Any] | None = None
        self._ultimos_alertas_liberados: list[
            dict[str, Any]
        ] = []

        self._ultimo_erro: str | None = None
        self._ultimo_erro_watchlist: str | None = None

        self._iniciado_em: str | None = None
        self._parado_em: str | None = None
        self._ultima_execucao_em: str | None = None
        self._proxima_execucao_em: str | None = None

        self._ultima_duracao_ms = 0.0

        self._ciclos_iniciados = 0
        self._ciclos_concluidos = 0
        self._ciclos_com_erro = 0
        self._ciclos_ignorados = 0

        self._total_surebets_recebidas = 0
        self._total_surebets_processadas = 0
        self._total_sucessos = 0
        self._total_erros = 0

        self._total_alertas_brutos = 0
        self._total_alertas_liberados = 0
        self._total_alertas_bloqueados = 0
        self._total_erros_antispam = 0
        self._total_alertas_despachados = 0
        self._total_envios_canais = 0
        self._total_falhas_dispatch = 0
        self._ciclos_com_dispatch = 0

        self._ciclos_watchlist = 0
        self._ciclos_watchlist_com_erro = 0
        self._total_watchlist_itens_ativos = 0
        self._total_watchlist_processados = 0
        self._total_watchlist_ausentes = 0
        self._total_watchlist_desativados = 0
        self._total_watchlist_conversoes = 0
        self._total_promocoes_automaticas = 0
        self._total_alertas_promocao_gerados = 0
        self._total_alertas_promocao_liberados = 0
        self._total_alertas_promocao_bloqueados = 0
        self._total_alertas_promocao_despachados = 0
        self._total_falhas_promocao = 0

        self._ciclos_com_alerta_bruto = 0
        self._ciclos_com_alerta_liberado = 0

        self._alertas_liberados_por_nivel: dict[
            str,
            int,
        ] = {
            "CRITICO": 0,
            "ALTO": 0,
            "MODERADO": 0,
            "BAIXO": 0,
            "INFORMATIVO": 0,
            "SEM_ALERTA": 0,
        }

    def _definir_status(
        self,
        status: str,
    ) -> None:
        """
        Atualiza o status interno.
        """

        with self._lock:
            self._status = status

    def _calcular_proxima_execucao(
        self,
    ) -> str:
        """
        Calcula a próxima execução estimada.
        """

        proximo_timestamp = (
            time.time()
            + self.intervalo_segundos
        )

        return datetime.fromtimestamp(
            proximo_timestamp,
            tz=timezone.utc,
        ).isoformat()

    def _obter_surebets(
        self,
    ) -> list[Any]:
        """
        Executa a fonte de dados e valida o retorno.
        """

        resultado = self.fonte_surebets()

        if resultado is None:
            return []

        if not isinstance(
            resultado,
            list,
        ):
            raise TypeError(
                "A fonte de surebets deve retornar "
                "uma lista."
            )

        return resultado

    def _registrar_alertas(
        self,
        *,
        alert_result: dict[str, Any],
        dedup_result: dict[str, Any],
        alertas_liberados: list[dict[str, Any]],
    ) -> None:
        """
        Atualiza as estatísticas acumuladas de alertas
        e anti-spam.
        """

        total_brutos = _normalizar_inteiro(
            alert_result.get(
                "total_alerts",
                0,
            )
        )

        total_liberados = _normalizar_inteiro(
            dedup_result.get(
                "total_emitted",
                len(
                    alertas_liberados,
                ),
            )
        )

        total_bloqueados = _normalizar_inteiro(
            dedup_result.get(
                "total_blocked",
                0,
            )
        )

        total_erros = _normalizar_inteiro(
            dedup_result.get(
                "total_errors",
                0,
            )
        )

        with self._lock:
            self._ultimos_alertas_brutos = (
                deepcopy(
                    alert_result,
                )
            )

            self._ultimo_resultado_antispam = (
                deepcopy(
                    dedup_result,
                )
            )

            self._ultimos_alertas_liberados = (
                deepcopy(
                    alertas_liberados,
                )
            )

            self._total_alertas_brutos += (
                total_brutos
            )

            self._total_alertas_liberados += (
                total_liberados
            )

            self._total_alertas_bloqueados += (
                total_bloqueados
            )

            self._total_erros_antispam += (
                total_erros
            )

            if total_brutos > 0:
                self._ciclos_com_alerta_bruto += 1

            if total_liberados > 0:
                self._ciclos_com_alerta_liberado += 1

            for alerta in alertas_liberados:
                nivel = str(
                    alerta.get(
                        "alert_level",
                        "SEM_ALERTA",
                    )
                ).strip().upper()

                if (
                    nivel
                    not in self._alertas_liberados_por_nivel
                ):
                    nivel = "SEM_ALERTA"

                self._alertas_liberados_por_nivel[
                    nivel
                ] += 1

    def _registrar_dispatch(
        self,
        dispatch_result: dict[str, Any],
    ) -> None:
        """
        Atualiza as estatísticas acumuladas do
        Alert Dispatcher.
        """

        total_alertas = _normalizar_inteiro(
            dispatch_result.get(
                "total_alerts_dispatched",
                0,
            )
        )

        total_envios = _normalizar_inteiro(
            dispatch_result.get(
                "total_channel_sends",
                0,
            )
        )

        total_falhas = _normalizar_inteiro(
            dispatch_result.get(
                "total_failures",
                0,
            )
        )

        with self._lock:
            self._ultimo_resultado_dispatch = deepcopy(
                dispatch_result,
            )

            self._total_alertas_despachados += (
                total_alertas
            )

            self._total_envios_canais += (
                total_envios
            )

            self._total_falhas_dispatch += (
                total_falhas
            )

            if total_alertas > 0:
                self._ciclos_com_dispatch += 1

    def _executar_pipeline_watchlist(
        self,
    ) -> dict[str, Any]:
        """
        Executa de forma isolada o pipeline:

        Watchlist Monitor
        -> Auto Promotion Engine
        -> Lifecycle / Anti-spam / Dispatcher

        Qualquer falha neste pipeline é registrada sem
        interromper o pipeline principal de surebets.
        """

        if not self.watchlist_habilitada:
            return {
                "pipeline": "WATCHLIST_PIPELINE",
                "status": "DESABILITADO",
                "executed": False,
                "monitor_result": None,
                "promotion_result": None,
                "error": None,
            }

        try:
            monitor_result = (
                self.watchlist_monitor
                .executar_ciclo()
            )

            promotion_result = (
                self.auto_promotion_engine
                .processar_seguro(
                    monitor_result,
                )
            )

            monitor_status = str(
                monitor_result.get(
                    "status",
                    "SEM_STATUS",
                )
            ).upper()

            promotion_status = str(
                promotion_result.get(
                    "status",
                    "SEM_STATUS",
                )
            ).upper()

            pipeline_status = (
                "PARCIAL"
                if (
                    monitor_status in {
                        STATUS_ERRO,
                        "PARCIAL",
                    }
                    or promotion_status in {
                        STATUS_ERRO,
                        "PARCIAL",
                    }
                )
                else STATUS_OK
            )

            resultado = {
                "pipeline": "WATCHLIST_PIPELINE",
                "status": pipeline_status,
                "executed": True,
                "monitor_result": monitor_result,
                "promotion_result": promotion_result,
                "error": None,
            }

            with self._lock:
                self._ciclos_watchlist += 1
                self._ultimo_resultado_watchlist = deepcopy(
                    monitor_result,
                )
                self._ultimo_resultado_auto_promotion = deepcopy(
                    promotion_result,
                )
                self._ultimo_erro_watchlist = None

                self._total_watchlist_itens_ativos += (
                    _normalizar_inteiro(
                        monitor_result.get(
                            "total_active_items",
                            0,
                        )
                    )
                )
                self._total_watchlist_processados += (
                    _normalizar_inteiro(
                        monitor_result.get(
                            "total_processed",
                            0,
                        )
                    )
                )
                self._total_watchlist_ausentes += (
                    _normalizar_inteiro(
                        monitor_result.get(
                            "total_missing",
                            0,
                        )
                    )
                )
                self._total_watchlist_desativados += (
                    _normalizar_inteiro(
                        monitor_result.get(
                            "total_deactivated",
                            0,
                        )
                    )
                )
                self._total_watchlist_conversoes += (
                    _normalizar_inteiro(
                        monitor_result.get(
                            "total_converted_to_surebet",
                            0,
                        )
                    )
                )
                self._total_promocoes_automaticas += (
                    _normalizar_inteiro(
                        promotion_result.get(
                            "promoted",
                            0,
                        )
                    )
                )
                self._total_alertas_promocao_gerados += (
                    _normalizar_inteiro(
                        promotion_result.get(
                            "alerts_generated",
                            0,
                        )
                    )
                )
                self._total_alertas_promocao_liberados += (
                    _normalizar_inteiro(
                        promotion_result.get(
                            "alerts_released",
                            0,
                        )
                    )
                )
                self._total_alertas_promocao_bloqueados += (
                    _normalizar_inteiro(
                        promotion_result.get(
                            "alerts_blocked",
                            0,
                        )
                    )
                )
                self._total_alertas_promocao_despachados += (
                    _normalizar_inteiro(
                        promotion_result.get(
                            "alerts_dispatched",
                            0,
                        )
                    )
                )
                self._total_falhas_promocao += (
                    _normalizar_inteiro(
                        promotion_result.get(
                            "errors",
                            0,
                        )
                    )
                    + _normalizar_inteiro(
                        promotion_result.get(
                            "dispatch_failures",
                            0,
                        )
                    )
                    + _normalizar_inteiro(
                        promotion_result.get(
                            "lifecycle_errors",
                            0,
                        )
                    )
                )

                if pipeline_status != STATUS_OK:
                    self._ciclos_watchlist_com_erro += 1

            return resultado

        except Exception as erro:
            LOGGER.exception(
                "Erro durante o pipeline da Watchlist."
            )

            with self._lock:
                self._ciclos_watchlist += 1
                self._ciclos_watchlist_com_erro += 1
                self._total_falhas_promocao += 1
                self._ultimo_erro_watchlist = str(
                    erro,
                )

            return {
                "pipeline": "WATCHLIST_PIPELINE",
                "status": STATUS_ERRO,
                "executed": False,
                "monitor_result": None,
                "promotion_result": None,
                "error": str(
                    erro,
                ),
            }

    def executar_ciclo(
        self,
        *,
        forcar_recalculo: bool = False,
    ) -> dict[str, Any]:
        """
        Executa um ciclo completo:

        1. Busca as surebets.
        2. Executa o Batch Orchestrator.
        3. Gera os alertas brutos.
        4. Aplica deduplicação e anti-spam.
        5. Executa o Watchlist Monitor.
        6. Processa conversões no Auto Promotion.
        7. Retorna os resultados consolidados.
        """

        if not self._execution_lock.acquire(
            blocking=False,
        ):
            with self._lock:
                self._ciclos_ignorados += 1

            return {
                "scheduler": "AI_SCHEDULER",
                "version": self.version,
                "status": "CICLO_IGNORADO",
                "executed": False,
                "message": (
                    "Já existe um ciclo em execução."
                ),
            }

        inicio = time.perf_counter()

        try:
            self._definir_status(
                STATUS_EXECUTANDO,
            )

            with self._lock:
                self._ciclos_iniciados += 1
                self._ultima_execucao_em = _agora_iso()
                self._ultimo_erro = None

            surebets = self._obter_surebets()

            incluir_completo_interno = (
                self.incluir_resultado_completo
                or self.alertas_habilitados
            )

            batch_result_interno = (
                executar_orchestrator_lote_seguro(
                    surebets,
                    paralelo=self.paralelo,
                    max_workers=self.max_workers,
                    forcar_recalculo=(
                        forcar_recalculo
                    ),
                    similarity_kwargs=(
                        self.similarity_kwargs
                    ),
                    usar_cache=self.usar_cache,
                    ordenar_resultados=True,
                    incluir_resultado_completo=(
                        incluir_completo_interno
                    ),
                )
            )

            if self.alertas_habilitados:
                alert_result = analisar_alertas_lote(
                    batch_result_interno,
                    minimum_score=(
                        self.minimum_alert_score
                    ),
                    channels=(
                        self.alert_channels
                        or None
                    ),
                    only_alerts=(
                        self.somente_alertas_ativos
                    ),
                )
            else:
                alert_result = {
                    "engine": "ALERT_ENGINE_BATCH",
                    "engine_version": "1.0.0",
                    "status": "DESABILITADO",
                    "generated_at": _agora_iso(),
                    "total_items": len(
                        surebets,
                    ),
                    "total_evaluated": 0,
                    "total_without_full_result": 0,
                    "total_alerts": 0,
                    "minimum_score": (
                        self.minimum_alert_score
                    ),
                    "only_alerts": True,
                    "alerts": [],
                }

            if (
                self.alertas_habilitados
                and self.antispam_habilitado
            ):
                dedup_result = (
                    processar_alertas_antispam(
                        alert_result,
                    )
                )

                alertas_liberados = (
                    _extrair_alertas_liberados(
                        dedup_result,
                    )
                )

            else:
                alertas_brutos = [
                    deepcopy(
                        item,
                    )
                    for item in _normalizar_lista(
                        alert_result.get(
                            "alerts",
                        )
                    )
                    if isinstance(
                        item,
                        dict,
                    )
                ]

                alertas_liberados = alertas_brutos

                dedup_result = {
                    "deduplicator": (
                        "ALERT_DEDUPLICATOR_BATCH"
                    ),
                    "version": "1.0.0",
                    "status": (
                        "DESABILITADO"
                        if not self.antispam_habilitado
                        else "SEM_ALERTAS"
                    ),
                    "generated_at": _agora_iso(),
                    "total_received": len(
                        alertas_brutos,
                    ),
                    "total_emitted": len(
                        alertas_brutos,
                    ),
                    "total_blocked": 0,
                    "total_errors": 0,
                    "emitted": [],
                    "blocked": [],
                    "errors": [],
                    "statistics": {},
                }

            self._registrar_alertas(
                alert_result=alert_result,
                dedup_result=dedup_result,
                alertas_liberados=(
                    alertas_liberados
                ),
            )

            if self.dispatcher_habilitado:
                dispatch_result = dispatch_alertas(
                    alertas_liberados,
                )
            else:
                dispatch_result = {
                    "dispatcher": (
                        "ALERT_DISPATCHER_BATCH"
                    ),
                    "version": "1.0.0",
                    "status": "DESABILITADO",
                    "generated_at": _agora_iso(),
                    "total_received": len(
                        alertas_liberados,
                    ),
                    "total_processed": 0,
                    "total_alerts_dispatched": 0,
                    "total_channel_sends": 0,
                    "total_failures": 0,
                    "results": [],
                    "errors": [],
                    "statistics": {},
                }

            self._registrar_dispatch(
                dispatch_result,
            )

            watchlist_pipeline_result = (
                self._executar_pipeline_watchlist()
            )

            if self.incluir_resultado_completo:
                batch_result_publico = (
                    batch_result_interno
                )
            else:
                batch_result_publico = (
                    _remover_resultados_completos(
                        batch_result_interno,
                    )
                )

            duracao_ms = (
                time.perf_counter()
                - inicio
            ) * 1000

            estatisticas = _normalizar_objeto(
                batch_result_publico.get(
                    "statistics",
                )
            )

            resultado_ciclo = {
                "scheduler": "AI_SCHEDULER",
                "version": self.version,
                "status": "CICLO_CONCLUIDO",
                "executed": True,
                "duration_ms": round(
                    duracao_ms,
                    4,
                ),
                "batch_result": (
                    batch_result_publico
                ),
                "alert_result": alert_result,
                "deduplication_result": (
                    dedup_result
                ),
                "dispatch_result": (
                    dispatch_result
                ),
                "watchlist_pipeline_result": (
                    watchlist_pipeline_result
                ),
                "alerts": alertas_liberados,
                "summary": {
                    "surebets_received": (
                        _normalizar_inteiro(
                            batch_result_publico.get(
                                "total_received",
                                0,
                            )
                        )
                    ),
                    "surebets_success": (
                        _normalizar_inteiro(
                            estatisticas.get(
                                "total_success",
                                0,
                            )
                        )
                    ),
                    "surebets_errors": (
                        _normalizar_inteiro(
                            estatisticas.get(
                                "total_errors",
                                0,
                            )
                        )
                    ),
                    "raw_alerts_generated": (
                        _normalizar_inteiro(
                            alert_result.get(
                                "total_alerts",
                                0,
                            )
                        )
                    ),
                    "alerts_released": (
                        len(
                            alertas_liberados,
                        )
                    ),
                    "alerts_blocked": (
                        _normalizar_inteiro(
                            dedup_result.get(
                                "total_blocked",
                                0,
                            )
                        )
                    ),
                    "antispam_errors": (
                        _normalizar_inteiro(
                            dedup_result.get(
                                "total_errors",
                                0,
                            )
                        )
                    ),
                    "alerts_dispatched": (
                        _normalizar_inteiro(
                            dispatch_result.get(
                                "total_alerts_dispatched",
                                0,
                            )
                        )
                    ),
                    "channel_sends": (
                        _normalizar_inteiro(
                            dispatch_result.get(
                                "total_channel_sends",
                                0,
                            )
                        )
                    ),
                    "dispatch_failures": (
                        _normalizar_inteiro(
                            dispatch_result.get(
                                "total_failures",
                                0,
                            )
                        )
                    ),
                    "watchlist_enabled": (
                        self.watchlist_habilitada
                    ),
                    "watchlist_status": (
                        watchlist_pipeline_result.get(
                            "status",
                        )
                    ),
                    "watchlist_processed": (
                        _normalizar_inteiro(
                            _normalizar_objeto(
                                watchlist_pipeline_result.get(
                                    "monitor_result",
                                )
                            ).get(
                                "total_processed",
                                0,
                            )
                        )
                    ),
                    "watchlist_conversions": (
                        _normalizar_inteiro(
                            _normalizar_objeto(
                                watchlist_pipeline_result.get(
                                    "monitor_result",
                                )
                            ).get(
                                "total_converted_to_surebet",
                                0,
                            )
                        )
                    ),
                    "automatic_promotions": (
                        _normalizar_inteiro(
                            _normalizar_objeto(
                                watchlist_pipeline_result.get(
                                    "promotion_result",
                                )
                            ).get(
                                "promoted",
                                0,
                            )
                        )
                    ),
                    "promotion_alerts_generated": (
                        _normalizar_inteiro(
                            _normalizar_objeto(
                                watchlist_pipeline_result.get(
                                    "promotion_result",
                                )
                            ).get(
                                "alerts_generated",
                                0,
                            )
                        )
                    ),
                    "promotion_alerts_dispatched": (
                        _normalizar_inteiro(
                            _normalizar_objeto(
                                watchlist_pipeline_result.get(
                                    "promotion_result",
                                )
                            ).get(
                                "alerts_dispatched",
                                0,
                            )
                        )
                    ),
                },
            }

            with self._lock:
                self._ciclos_concluidos += 1
                self._ultimo_resultado = deepcopy(
                    resultado_ciclo,
                )
                self._ultima_duracao_ms = round(
                    duracao_ms,
                    4,
                )

                self._total_surebets_recebidas += (
                    _normalizar_inteiro(
                        batch_result_publico.get(
                            "total_received",
                        )
                    )
                )

                self._total_surebets_processadas += (
                    _normalizar_inteiro(
                        estatisticas.get(
                            "total_processed",
                        )
                    )
                )

                self._total_sucessos += (
                    _normalizar_inteiro(
                        estatisticas.get(
                            "total_success",
                        )
                    )
                )

                self._total_erros += (
                    _normalizar_inteiro(
                        estatisticas.get(
                            "total_errors",
                        )
                    )
                )

                self._proxima_execucao_em = (
                    self._calcular_proxima_execucao()
                )

            self._definir_status(
                STATUS_AGUARDANDO,
            )

            return resultado_ciclo

        except Exception as erro:
            duracao_ms = (
                time.perf_counter()
                - inicio
            ) * 1000

            LOGGER.exception(
                "Erro durante o ciclo do "
                "AI Scheduler."
            )

            with self._lock:
                self._ciclos_com_erro += 1
                self._ultimo_erro = str(
                    erro,
                )
                self._ultima_duracao_ms = round(
                    duracao_ms,
                    4,
                )

            self._definir_status(
                STATUS_ERRO,
            )

            return {
                "scheduler": "AI_SCHEDULER",
                "version": self.version,
                "status": STATUS_ERRO,
                "executed": False,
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

    def _loop(
        self,
    ) -> None:
        """
        Loop interno executado em thread separada.
        """

        if self.executar_imediatamente:
            self.executar_ciclo()

        while not self._stop_event.is_set():
            self._definir_status(
                STATUS_AGUARDANDO,
            )

            with self._lock:
                self._proxima_execucao_em = (
                    self._calcular_proxima_execucao()
                )

            interrompido = self._stop_event.wait(
                self.intervalo_segundos,
            )

            if interrompido:
                break

            self.executar_ciclo()

        self._definir_status(
            STATUS_PARADO,
        )

    def iniciar(
        self,
    ) -> dict[str, Any]:
        """
        Inicia o Scheduler em uma thread separada.
        """

        with self._lock:
            if (
                self._thread is not None
                and self._thread.is_alive()
            ):
                return {
                    "scheduler": "AI_SCHEDULER",
                    "version": self.version,
                    "status": self._status,
                    "started": False,
                    "message": (
                        "O Scheduler já está em execução."
                    ),
                }

            self._stop_event.clear()

            self._thread = threading.Thread(
                target=self._loop,
                name="ai-scheduler",
                daemon=True,
            )

            self._iniciado_em = _agora_iso()
            self._parado_em = None
            self._status = STATUS_AGUARDANDO

            self._thread.start()

        return {
            "scheduler": "AI_SCHEDULER",
            "version": self.version,
            "status": self._status,
            "started": True,
            "started_at": self._iniciado_em,
            "interval_seconds": (
                self.intervalo_segundos
            ),
        }

    def parar(
        self,
        *,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        """
        Solicita a parada segura do Scheduler.
        """

        with self._lock:
            thread = self._thread

            if (
                thread is None
                or not thread.is_alive()
            ):
                self._status = STATUS_PARADO

                return {
                    "scheduler": "AI_SCHEDULER",
                    "version": self.version,
                    "status": STATUS_PARADO,
                    "stopped": False,
                    "message": (
                        "O Scheduler já está parado."
                    ),
                }

            self._stop_event.set()

        thread.join(
            timeout=max(
                0.0,
                _normalizar_numero(
                    timeout,
                    10.0,
                ),
            )
        )

        ainda_ativo = thread.is_alive()

        with self._lock:
            if not ainda_ativo:
                self._status = STATUS_PARADO
                self._thread = None
                self._parado_em = _agora_iso()

        return {
            "scheduler": "AI_SCHEDULER",
            "version": self.version,
            "status": self._status,
            "stopped": not ainda_ativo,
            "stopped_at": self._parado_em,
        }

    def reiniciar(
        self,
    ) -> dict[str, Any]:
        """
        Reinicia o Scheduler.
        """

        self.parar()

        return self.iniciar()

    def rodando(
        self,
    ) -> bool:
        """
        Indica se a thread está ativa.
        """

        with self._lock:
            return bool(
                self._thread is not None
                and self._thread.is_alive()
            )

    def ultimo_resultado(
        self,
    ) -> dict[str, Any] | None:
        """
        Retorna o resultado completo do último ciclo.
        """

        with self._lock:
            return deepcopy(
                self._ultimo_resultado,
            )

    def ultimos_alertas_brutos(
        self,
    ) -> dict[str, Any] | None:
        """
        Retorna os alertas antes do anti-spam.
        """

        with self._lock:
            return deepcopy(
                self._ultimos_alertas_brutos,
            )

    def ultimo_resultado_antispam(
        self,
    ) -> dict[str, Any] | None:
        """
        Retorna o último resultado do deduplicador.
        """

        with self._lock:
            return deepcopy(
                self._ultimo_resultado_antispam,
            )

    def ultimo_resultado_dispatch(
        self,
    ) -> dict[str, Any] | None:
        """
        Retorna o último resultado do Dispatcher.
        """

        with self._lock:
            return deepcopy(
                self._ultimo_resultado_dispatch,
            )

    def ultimos_alertas_liberados(
        self,
    ) -> list[dict[str, Any]]:
        """
        Retorna somente os alertas prontos para envio.
        """

        with self._lock:
            return deepcopy(
                self._ultimos_alertas_liberados,
            )

    def ultimo_resultado_watchlist(
        self,
    ) -> dict[str, Any] | None:
        """
        Retorna o último resultado do Watchlist Monitor.
        """

        with self._lock:
            return deepcopy(
                self._ultimo_resultado_watchlist,
            )

    def ultimo_resultado_auto_promotion(
        self,
    ) -> dict[str, Any] | None:
        """
        Retorna o último resultado do Auto Promotion.
        """

        with self._lock:
            return deepcopy(
                self._ultimo_resultado_auto_promotion,
            )

    def status(
        self,
    ) -> dict[str, Any]:
        """
        Retorna o estado completo do Scheduler.
        """

        with self._lock:
            return {
                "scheduler": "AI_SCHEDULER",
                "version": self.version,
                "status": self._status,
                "running": self.rodando(),
                "configuration": {
                    "interval_seconds": (
                        self.intervalo_segundos
                    ),
                    "parallel": self.paralelo,
                    "max_workers": (
                        self.max_workers
                    ),
                    "cache_enabled": (
                        self.usar_cache
                    ),
                    "include_full_result": (
                        self.incluir_resultado_completo
                    ),
                    "execute_immediately": (
                        self.executar_imediatamente
                    ),
                    "similarity_kwargs": (
                        self.similarity_kwargs
                    ),
                    "alerts_enabled": (
                        self.alertas_habilitados
                    ),
                    "minimum_alert_score": (
                        self.minimum_alert_score
                    ),
                    "alert_channels": (
                        self.alert_channels
                    ),
                    "only_active_alerts": (
                        self.somente_alertas_ativos
                    ),
                    "antispam_enabled": (
                        self.antispam_habilitado
                    ),
                    "dispatcher_enabled": (
                        self.dispatcher_habilitado
                    ),
                    "watchlist_enabled": (
                        self.watchlist_habilitada
                    ),
                },
                "timestamps": {
                    "started_at": self._iniciado_em,
                    "stopped_at": self._parado_em,
                    "last_execution_at": (
                        self._ultima_execucao_em
                    ),
                    "next_execution_at": (
                        self._proxima_execucao_em
                    ),
                },
                "statistics": {
                    "cycles_started": (
                        self._ciclos_iniciados
                    ),
                    "cycles_completed": (
                        self._ciclos_concluidos
                    ),
                    "cycles_with_error": (
                        self._ciclos_com_erro
                    ),
                    "cycles_skipped": (
                        self._ciclos_ignorados
                    ),
                    "total_surebets_received": (
                        self._total_surebets_recebidas
                    ),
                    "total_surebets_processed": (
                        self._total_surebets_processadas
                    ),
                    "total_success": (
                        self._total_sucessos
                    ),
                    "total_errors": (
                        self._total_erros
                    ),
                    "last_duration_ms": (
                        self._ultima_duracao_ms
                    ),
                    "total_raw_alerts": (
                        self._total_alertas_brutos
                    ),
                    "total_alerts_released": (
                        self._total_alertas_liberados
                    ),
                    "total_alerts_blocked": (
                        self._total_alertas_bloqueados
                    ),
                    "total_antispam_errors": (
                        self._total_erros_antispam
                    ),
                    "total_alerts_dispatched": (
                        self._total_alertas_despachados
                    ),
                    "total_channel_sends": (
                        self._total_envios_canais
                    ),
                    "total_dispatch_failures": (
                        self._total_falhas_dispatch
                    ),
                    "cycles_with_dispatch": (
                        self._ciclos_com_dispatch
                    ),
                    "cycles_with_raw_alert": (
                        self._ciclos_com_alerta_bruto
                    ),
                    "cycles_with_released_alert": (
                        self._ciclos_com_alerta_liberado
                    ),
                    "watchlist_cycles": (
                        self._ciclos_watchlist
                    ),
                    "watchlist_cycles_with_error": (
                        self._ciclos_watchlist_com_erro
                    ),
                    "total_watchlist_active_items": (
                        self._total_watchlist_itens_ativos
                    ),
                    "total_watchlist_processed": (
                        self._total_watchlist_processados
                    ),
                    "total_watchlist_missing": (
                        self._total_watchlist_ausentes
                    ),
                    "total_watchlist_deactivated": (
                        self._total_watchlist_desativados
                    ),
                    "total_watchlist_conversions": (
                        self._total_watchlist_conversoes
                    ),
                    "total_automatic_promotions": (
                        self._total_promocoes_automaticas
                    ),
                    "total_promotion_alerts_generated": (
                        self._total_alertas_promocao_gerados
                    ),
                    "total_promotion_alerts_released": (
                        self._total_alertas_promocao_liberados
                    ),
                    "total_promotion_alerts_blocked": (
                        self._total_alertas_promocao_bloqueados
                    ),
                    "total_promotion_alerts_dispatched": (
                        self._total_alertas_promocao_despachados
                    ),
                    "total_promotion_failures": (
                        self._total_falhas_promocao
                    ),
                    "released_alerts_by_level": dict(
                        self._alertas_liberados_por_nivel
                    ),
                },
                "last_error": self._ultimo_erro,
                "last_watchlist_error": (
                    self._ultimo_erro_watchlist
                ),
                "last_watchlist_status": (
                    self._ultimo_resultado_watchlist.get(
                        "status",
                    )
                    if isinstance(
                        self._ultimo_resultado_watchlist,
                        dict,
                    )
                    else None
                ),
                "last_auto_promotion_status": (
                    self._ultimo_resultado_auto_promotion.get(
                        "status",
                    )
                    if isinstance(
                        self._ultimo_resultado_auto_promotion,
                        dict,
                    )
                    else None
                ),
                "last_batch_status": (
                    self._ultimo_resultado.get(
                        "batch_result",
                        {},
                    ).get(
                        "status",
                    )
                    if isinstance(
                        self._ultimo_resultado,
                        dict,
                    )
                    else None
                ),
                "last_alert_status": (
                    self._ultimos_alertas_brutos.get(
                        "status",
                    )
                    if isinstance(
                        self._ultimos_alertas_brutos,
                        dict,
                    )
                    else None
                ),
                "last_raw_alert_count": (
                    _normalizar_inteiro(
                        self._ultimos_alertas_brutos.get(
                            "total_alerts",
                            0,
                        )
                    )
                    if isinstance(
                        self._ultimos_alertas_brutos,
                        dict,
                    )
                    else 0
                ),
                "last_released_alert_count": len(
                    self._ultimos_alertas_liberados
                ),
                "last_dispatch_status": (
                    self._ultimo_resultado_dispatch.get(
                        "status",
                    )
                    if isinstance(
                        self._ultimo_resultado_dispatch,
                        dict,
                    )
                    else None
                ),
                "last_dispatched_alert_count": (
                    _normalizar_inteiro(
                        self._ultimo_resultado_dispatch.get(
                            "total_alerts_dispatched",
                            0,
                        )
                    )
                    if isinstance(
                        self._ultimo_resultado_dispatch,
                        dict,
                    )
                    else 0
                ),
                "last_blocked_alert_count": (
                    _normalizar_inteiro(
                        self._ultimo_resultado_antispam.get(
                            "total_blocked",
                            0,
                        )
                    )
                    if isinstance(
                        self._ultimo_resultado_antispam,
                        dict,
                    )
                    else 0
                ),
            }


_SCHEDULER_INSTANCE: AIScheduler | None = None
_SCHEDULER_INSTANCE_LOCK = threading.Lock()


def configurar_scheduler(
    *,
    fonte_surebets: Callable[[], list[Any]],
    intervalo_segundos: float = 10.0,
    paralelo: bool = True,
    max_workers: int = 8,
    usar_cache: bool = True,
    similarity_kwargs: dict[str, Any] | None = None,
    incluir_resultado_completo: bool = False,
    executar_imediatamente: bool = True,
    alertas_habilitados: bool = True,
    minimum_alert_score: float = 50.0,
    alert_channels: list[str] | None = None,
    somente_alertas_ativos: bool = True,
    antispam_habilitado: bool = True,
    dispatcher_habilitado: bool = True,
    watchlist_habilitada: bool = True,
    watchlist_monitor: WatchlistMonitor | None = None,
    auto_promotion_engine: AutoPromotionEngine | None = None,
) -> AIScheduler:
    """
    Cria ou substitui a instância global.
    """

    global _SCHEDULER_INSTANCE

    with _SCHEDULER_INSTANCE_LOCK:
        if (
            _SCHEDULER_INSTANCE is not None
            and _SCHEDULER_INSTANCE.rodando()
        ):
            _SCHEDULER_INSTANCE.parar()

        _SCHEDULER_INSTANCE = AIScheduler(
            fonte_surebets=fonte_surebets,
            intervalo_segundos=(
                intervalo_segundos
            ),
            paralelo=paralelo,
            max_workers=max_workers,
            usar_cache=usar_cache,
            similarity_kwargs=(
                similarity_kwargs
            ),
            incluir_resultado_completo=(
                incluir_resultado_completo
            ),
            executar_imediatamente=(
                executar_imediatamente
            ),
            alertas_habilitados=(
                alertas_habilitados
            ),
            minimum_alert_score=(
                minimum_alert_score
            ),
            alert_channels=(
                alert_channels
            ),
            somente_alertas_ativos=(
                somente_alertas_ativos
            ),
            antispam_habilitado=(
                antispam_habilitado
            ),
            dispatcher_habilitado=(
                dispatcher_habilitado
            ),
            watchlist_habilitada=(
                watchlist_habilitada
            ),
            watchlist_monitor=(
                watchlist_monitor
            ),
            auto_promotion_engine=(
                auto_promotion_engine
            ),
        )

    return _SCHEDULER_INSTANCE


def obter_scheduler() -> AIScheduler:
    """
    Retorna a instância global configurada.
    """

    if _SCHEDULER_INSTANCE is None:
        raise RuntimeError(
            "O Scheduler ainda não foi configurado."
        )

    return _SCHEDULER_INSTANCE


def iniciar_scheduler() -> dict[str, Any]:
    """
    Inicia a instância global.
    """

    return obter_scheduler().iniciar()


def parar_scheduler(
    *,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """
    Para a instância global.
    """

    return obter_scheduler().parar(
        timeout=timeout,
    )


def executar_ciclo_scheduler(
    *,
    forcar_recalculo: bool = False,
) -> dict[str, Any]:
    """
    Executa manualmente um ciclo.
    """

    return obter_scheduler().executar_ciclo(
        forcar_recalculo=(
            forcar_recalculo
        ),
    )


def obter_status_scheduler() -> dict[str, Any]:
    """
    Retorna o status da instância global.
    """

    if _SCHEDULER_INSTANCE is None:
        return {
            "scheduler": "AI_SCHEDULER",
            "version": SCHEDULER_VERSION,
            "status": "NAO_CONFIGURADO",
            "running": False,
        }

    return _SCHEDULER_INSTANCE.status()


def obter_ultimos_alertas_scheduler(
) -> list[dict[str, Any]]:
    """
    Retorna somente os alertas liberados e prontos
    para envio.
    """

    if _SCHEDULER_INSTANCE is None:
        return []

    return (
        _SCHEDULER_INSTANCE
        .ultimos_alertas_liberados()
    )


def obter_ultimos_alertas_brutos_scheduler(
) -> dict[str, Any] | None:
    """
    Retorna os alertas antes do anti-spam.
    """

    if _SCHEDULER_INSTANCE is None:
        return None

    return (
        _SCHEDULER_INSTANCE
        .ultimos_alertas_brutos()
    )


def obter_ultimo_antispam_scheduler(
) -> dict[str, Any] | None:
    """
    Retorna o último resultado do deduplicador.
    """

    if _SCHEDULER_INSTANCE is None:
        return None

    return (
        _SCHEDULER_INSTANCE
        .ultimo_resultado_antispam()
    )


def obter_ultimo_dispatch_scheduler(
) -> dict[str, Any] | None:
    """
    Retorna o último resultado do Alert Dispatcher.
    """

    if _SCHEDULER_INSTANCE is None:
        return None

    return (
        _SCHEDULER_INSTANCE
        .ultimo_resultado_dispatch()
    )

def obter_ultimo_watchlist_scheduler(
) -> dict[str, Any] | None:
    """
    Retorna o último resultado do Watchlist Monitor
    executado pelo Scheduler.
    """

    if _SCHEDULER_INSTANCE is None:
        return None

    return (
        _SCHEDULER_INSTANCE
        .ultimo_resultado_watchlist()
    )


def obter_ultimo_auto_promotion_scheduler(
) -> dict[str, Any] | None:
    """
    Retorna o último resultado do Auto Promotion
    executado pelo Scheduler.
    """

    if _SCHEDULER_INSTANCE is None:
        return None

    return (
        _SCHEDULER_INSTANCE
        .ultimo_resultado_auto_promotion()
    )