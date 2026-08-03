from __future__ import annotations

import logging
import threading
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


LOGGER = logging.getLogger(__name__)

ALERT_DISPATCHER_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_PARCIAL = "PARCIAL"
STATUS_ERRO = "ERRO"
STATUS_SEM_CANAIS = "SEM_CANAIS"
STATUS_SEM_ALERTAS = "SEM_ALERTAS"

CANAL_DASHBOARD = "dashboard"
CANAL_TELEGRAM = "telegram"
CANAL_WEBSOCKET = "websocket"
CANAL_EMAIL = "email"
CANAL_WHATSAPP = "whatsapp"


def _agora_iso() -> str:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


def _normalizar_texto(
    valor: Any,
    padrao: str = "",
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


def _normalizar_canais(
    canais: Any,
) -> list[str]:
    """
    Normaliza e remove canais duplicados.
    """

    resultado: list[str] = []

    for canal in _normalizar_lista(
        canais,
    ):
        nome = _normalizar_texto(
            canal,
        ).lower()

        if (
            nome
            and nome not in resultado
        ):
            resultado.append(
                nome,
            )

    return resultado


def _obter_identificador_alerta(
    alerta: dict[str, Any],
) -> str:
    """
    Cria um identificador legível para logs.
    """

    metadata = _normalizar_objeto(
        alerta.get(
            "metadata",
        )
    )

    surebet_id = metadata.get(
        "surebet_id",
        alerta.get(
            "surebet_id",
        ),
    )

    mercado = _normalizar_texto(
        metadata.get(
            "mercado",
            alerta.get(
                "mercado",
                "SEM_DADOS",
            ),
        ),
        "SEM_DADOS",
    ).upper()

    if surebet_id is not None:
        return (
            f"surebet:{surebet_id}:"
            f"mercado:{mercado}"
        )

    return (
        f"alerta:{alerta.get('alert_score', 0)}:"
        f"{mercado}"
    )


@dataclass(slots=True)
class DispatchChannelResult:
    """
    Resultado do envio para um canal.
    """

    channel: str
    status: str
    sent: bool
    sent_at: str | None = None
    message: str | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(
        default_factory=dict,
    )

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return {
            "channel": self.channel,
            "status": self.status,
            "sent": self.sent,
            "sent_at": self.sent_at,
            "message": self.message,
            "error": self.error,
            "metadata": self.metadata,
        }


class AlertDispatcher:
    """
    Encaminha alertas liberados para os canais
    configurados.

    A versão inicial possui suporte nativo ao canal
    dashboard e permite registrar handlers para
    canais futuros.
    """

    version = ALERT_DISPATCHER_VERSION

    def __init__(
        self,
        *,
        dashboard_max_items: int = 1000,
    ) -> None:
        self.dashboard_max_items = max(
            1,
            int(
                dashboard_max_items,
            ),
        )

        self._lock = threading.RLock()

        self._handlers: dict[
            str,
            Callable[
                [dict[str, Any]],
                dict[str, Any],
            ],
        ] = {}

        self._dashboard_alerts: list[
            dict[str, Any]
        ] = []

        self._dispatch_history: list[
            dict[str, Any]
        ] = []

        self._total_received = 0
        self._total_dispatch_attempts = 0
        self._total_sent = 0
        self._total_failed = 0
        self._total_without_channels = 0

        self._channel_statistics: dict[
            str,
            dict[str, int],
        ] = {}

        self._last_error: str | None = None

        self.registrar_canal(
            CANAL_DASHBOARD,
            self._enviar_dashboard,
        )

    def _obter_estatisticas_canal(
        self,
        canal: str,
    ) -> dict[str, int]:
        """
        Obtém ou cria as estatísticas de um canal.
        """

        if canal not in self._channel_statistics:
            self._channel_statistics[
                canal
            ] = {
                "attempts": 0,
                "sent": 0,
                "failed": 0,
            }

        return self._channel_statistics[
            canal
        ]

    def registrar_canal(
        self,
        canal: str,
        handler: Callable[
            [dict[str, Any]],
            dict[str, Any],
        ],
    ) -> dict[str, Any]:
        """
        Registra ou substitui o handler de um canal.
        """

        nome = _normalizar_texto(
            canal,
        ).lower()

        if not nome:
            raise ValueError(
                "O nome do canal não pode ser vazio."
            )

        if not callable(
            handler,
        ):
            raise TypeError(
                "O handler do canal deve ser uma função."
            )

        with self._lock:
            substituido = (
                nome in self._handlers
            )

            self._handlers[
                nome
            ] = handler

            self._obter_estatisticas_canal(
                nome,
            )

        return {
            "status": STATUS_OK,
            "channel": nome,
            "registered": True,
            "replaced": substituido,
        }

    def remover_canal(
        self,
        canal: str,
    ) -> dict[str, Any]:
        """
        Remove um handler registrado.
        """

        nome = _normalizar_texto(
            canal,
        ).lower()

        with self._lock:
            removido = (
                self._handlers.pop(
                    nome,
                    None,
                )
                is not None
            )

        return {
            "status": STATUS_OK,
            "channel": nome,
            "removed": removido,
        }

    def canais_disponiveis(
        self,
    ) -> list[str]:
        """
        Retorna os canais com handlers ativos.
        """

        with self._lock:
            return sorted(
                self._handlers.keys()
            )

    def _enviar_dashboard(
        self,
        alerta: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Armazena o alerta na fila interna do
        dashboard.
        """

        item = deepcopy(
            alerta,
        )

        item[
            "dispatched_at"
        ] = _agora_iso()

        with self._lock:
            self._dashboard_alerts.append(
                item,
            )

            excesso = (
                len(
                    self._dashboard_alerts,
                )
                - self.dashboard_max_items
            )

            if excesso > 0:
                del self._dashboard_alerts[
                    :excesso
                ]

        return {
            "status": STATUS_OK,
            "sent": True,
            "message": (
                "Alerta armazenado para o dashboard."
            ),
            "metadata": {
                "dashboard_items": len(
                    self._dashboard_alerts
                ),
            },
        }

    def _enviar_canal(
        self,
        *,
        canal: str,
        alerta: dict[str, Any],
    ) -> DispatchChannelResult:
        """
        Envia um alerta para um canal isoladamente.
        """

        nome = _normalizar_texto(
            canal,
        ).lower()

        with self._lock:
            handler = self._handlers.get(
                nome,
            )

            estatisticas = (
                self._obter_estatisticas_canal(
                    nome,
                )
            )

            estatisticas[
                "attempts"
            ] += 1

            self._total_dispatch_attempts += 1

        if handler is None:
            with self._lock:
                estatisticas[
                    "failed"
                ] += 1

                self._total_failed += 1

            return DispatchChannelResult(
                channel=nome,
                status=STATUS_ERRO,
                sent=False,
                error=(
                    "Não existe handler registrado "
                    "para este canal."
                ),
            )

        try:
            resposta = handler(
                deepcopy(
                    alerta,
                )
            )

            resposta_obj = (
                _normalizar_objeto(
                    resposta,
                )
            )

            enviado = bool(
                resposta_obj.get(
                    "sent",
                    resposta_obj.get(
                        "status",
                    )
                    == STATUS_OK,
                )
            )

            if enviado:
                with self._lock:
                    estatisticas[
                        "sent"
                    ] += 1

                    self._total_sent += 1
                    self._last_error = None

                return DispatchChannelResult(
                    channel=nome,
                    status=STATUS_OK,
                    sent=True,
                    sent_at=_agora_iso(),
                    message=resposta_obj.get(
                        "message",
                    ),
                    metadata=_normalizar_objeto(
                        resposta_obj.get(
                            "metadata",
                        )
                    ),
                )

            erro = _normalizar_texto(
                resposta_obj.get(
                    "error",
                    resposta_obj.get(
                        "message",
                        "O canal não confirmou o envio.",
                    ),
                ),
                "O canal não confirmou o envio.",
            )

            with self._lock:
                estatisticas[
                    "failed"
                ] += 1

                self._total_failed += 1
                self._last_error = erro

            return DispatchChannelResult(
                channel=nome,
                status=STATUS_ERRO,
                sent=False,
                error=erro,
                metadata=_normalizar_objeto(
                    resposta_obj.get(
                        "metadata",
                    )
                ),
            )

        except Exception as erro:
            LOGGER.exception(
                "Erro ao enviar alerta pelo canal %s.",
                nome,
            )

            with self._lock:
                estatisticas[
                    "failed"
                ] += 1

                self._total_failed += 1
                self._last_error = str(
                    erro,
                )

            return DispatchChannelResult(
                channel=nome,
                status=STATUS_ERRO,
                sent=False,
                error=str(
                    erro,
                ),
            )

    def dispatch(
        self,
        alerta: dict[str, Any],
        *,
        channels: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Encaminha um alerta para todos os canais
        selecionados.
        """

        if not isinstance(
            alerta,
            dict,
        ):
            raise TypeError(
                "O alerta deve ser um dicionário."
            )

        with self._lock:
            self._total_received += 1

        if not bool(
            alerta.get(
                "alert",
                True,
            )
        ):
            return {
                "dispatcher": "ALERT_DISPATCHER",
                "version": self.version,
                "status": STATUS_SEM_ALERTAS,
                "dispatched": False,
                "alert_id": (
                    _obter_identificador_alerta(
                        alerta,
                    )
                ),
                "channels": [],
                "results": [],
                "message": (
                    "O alerta está inativo."
                ),
            }

        canais = _normalizar_canais(
            channels
            if channels is not None
            else alerta.get(
                "channels",
                [],
            )
        )

        if not canais:
            with self._lock:
                self._total_without_channels += 1

            return {
                "dispatcher": "ALERT_DISPATCHER",
                "version": self.version,
                "status": STATUS_SEM_CANAIS,
                "dispatched": False,
                "alert_id": (
                    _obter_identificador_alerta(
                        alerta,
                    )
                ),
                "channels": [],
                "results": [],
                "message": (
                    "O alerta não possui canais "
                    "configurados."
                ),
            }

        resultados = [
            self._enviar_canal(
                canal=canal,
                alerta=alerta,
            ).to_dict()
            for canal in canais
        ]

        total_enviados = sum(
            1
            for resultado in resultados
            if resultado.get(
                "sent",
                False,
            )
        )

        total_falhas = (
            len(
                resultados,
            )
            - total_enviados
        )

        if total_falhas == 0:
            status = STATUS_OK

        elif total_enviados > 0:
            status = STATUS_PARCIAL

        else:
            status = STATUS_ERRO

        registro = {
            "dispatcher": "ALERT_DISPATCHER",
            "version": self.version,
            "status": status,
            "generated_at": _agora_iso(),
            "dispatched": (
                total_enviados > 0
            ),
            "alert_id": (
                _obter_identificador_alerta(
                    alerta,
                )
            ),
            "total_channels": len(
                canais,
            ),
            "total_sent": total_enviados,
            "total_failed": total_falhas,
            "channels": canais,
            "results": resultados,
            "alert": deepcopy(
                alerta,
            ),
        }

        with self._lock:
            self._dispatch_history.append(
                deepcopy(
                    registro,
                )
            )

            if len(
                self._dispatch_history,
            ) > self.dashboard_max_items:
                del self._dispatch_history[
                    :len(
                        self._dispatch_history,
                    )
                    - self.dashboard_max_items
                ]

        return registro

    def dispatch_batch(
        self,
        alerts: list[Any],
        *,
        channels: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Encaminha uma lista de alertas.
        """

        if not isinstance(
            alerts,
            list,
        ):
            raise TypeError(
                "alerts deve ser uma lista."
            )

        resultados: list[
            dict[str, Any]
        ] = []

        erros: list[
            dict[str, Any]
        ] = []

        for indice, alerta in enumerate(
            alerts,
        ):
            if not isinstance(
                alerta,
                dict,
            ):
                erros.append(
                    {
                        "index": indice,
                        "error": (
                            "O alerta deve ser "
                            "um dicionário."
                        ),
                    }
                )

                continue

            try:
                resultado = self.dispatch(
                    alerta,
                    channels=channels,
                )

                resultado[
                    "alert_index"
                ] = indice

                resultados.append(
                    resultado,
                )

            except Exception as erro:
                LOGGER.exception(
                    "Erro inesperado no dispatch "
                    "de alerta."
                )

                erros.append(
                    {
                        "index": indice,
                        "error": str(
                            erro,
                        ),
                    }
                )

        total_enviados = sum(
            item.get(
                "total_sent",
                0,
            )
            for item in resultados
        )

        total_falhas = (
            sum(
                item.get(
                    "total_failed",
                    0,
                )
                for item in resultados
            )
            + len(
                erros,
            )
        )

        if erros and not resultados:
            status = STATUS_ERRO

        elif erros or total_falhas > 0:
            status = STATUS_PARCIAL

        else:
            status = STATUS_OK

        if not alerts:
            status = STATUS_SEM_ALERTAS

        return {
            "dispatcher": (
                "ALERT_DISPATCHER_BATCH"
            ),
            "version": self.version,
            "status": status,
            "generated_at": _agora_iso(),
            "total_received": len(
                alerts,
            ),
            "total_processed": len(
                resultados,
            ),
            "total_alerts_dispatched": sum(
                1
                for item in resultados
                if item.get(
                    "dispatched",
                    False,
                )
            ),
            "total_channel_sends": (
                total_enviados
            ),
            "total_failures": (
                total_falhas
            ),
            "results": resultados,
            "errors": erros,
            "statistics": self.stats(),
        }

    def dashboard_alerts(
        self,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retorna os alertas armazenados para o
        dashboard, do mais recente para o mais antigo.
        """

        with self._lock:
            itens = list(
                reversed(
                    self._dashboard_alerts
                )
            )

            if limit is None:
                return deepcopy(
                    itens,
                )

            quantidade = max(
                0,
                int(
                    limit,
                ),
            )

            return deepcopy(
                itens[
                    :quantidade
                ]
            )

    def limpar_dashboard(
        self,
    ) -> dict[str, Any]:
        """
        Limpa a fila do dashboard.
        """

        with self._lock:
            quantidade = len(
                self._dashboard_alerts
            )

            self._dashboard_alerts.clear()

        return {
            "status": STATUS_OK,
            "removed": quantidade,
            "remaining": 0,
        }

    def history(
        self,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retorna o histórico de dispatch.
        """

        with self._lock:
            itens = list(
                reversed(
                    self._dispatch_history
                )
            )

            if limit is not None:
                itens = itens[
                    :max(
                        0,
                        int(
                            limit,
                        ),
                    )
                ]

            return deepcopy(
                itens,
            )

    def stats(
        self,
    ) -> dict[str, Any]:
        """
        Retorna estatísticas do dispatcher.
        """

        with self._lock:
            return {
                "version": self.version,
                "available_channels": (
                    sorted(
                        self._handlers.keys()
                    )
                ),
                "dashboard_items": len(
                    self._dashboard_alerts
                ),
                "history_items": len(
                    self._dispatch_history
                ),
                "total_received": (
                    self._total_received
                ),
                "total_dispatch_attempts": (
                    self._total_dispatch_attempts
                ),
                "total_sent": (
                    self._total_sent
                ),
                "total_failed": (
                    self._total_failed
                ),
                "total_without_channels": (
                    self._total_without_channels
                ),
                "channel_statistics": deepcopy(
                    self._channel_statistics
                ),
                "last_error": self._last_error,
            }


_DISPATCHER_INSTANCE = AlertDispatcher()


def obter_alert_dispatcher(
) -> AlertDispatcher:
    """
    Retorna a instância global.
    """

    return _DISPATCHER_INSTANCE


def dispatch_alerta(
    alerta: dict[str, Any],
    *,
    channels: list[str] | None = None,
) -> dict[str, Any]:
    """
    Encaminha um alerta individual.
    """

    return _DISPATCHER_INSTANCE.dispatch(
        alerta,
        channels=channels,
    )


def dispatch_alertas(
    alertas: list[Any],
    *,
    channels: list[str] | None = None,
) -> dict[str, Any]:
    """
    Encaminha uma lista de alertas.
    """

    return _DISPATCHER_INSTANCE.dispatch_batch(
        alertas,
        channels=channels,
    )


def obter_alertas_dashboard(
    *,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """
    Retorna os alertas do dashboard.
    """

    return _DISPATCHER_INSTANCE.dashboard_alerts(
        limit=limit,
    )


def obter_status_alert_dispatcher(
) -> dict[str, Any]:
    """
    Retorna o status global do dispatcher.
    """

    return _DISPATCHER_INSTANCE.stats()


def limpar_alertas_dashboard(
) -> dict[str, Any]:
    """
    Limpa os alertas armazenados no dashboard.
    """

    return _DISPATCHER_INSTANCE.limpar_dashboard()