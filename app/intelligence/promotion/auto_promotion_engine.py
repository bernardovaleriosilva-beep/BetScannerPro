from __future__ import annotations

import logging
import threading
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from app.intelligence.alert_deduplicator import (
    processar_alerta_antispam,
)
from app.intelligence.alert_dispatcher import (
    dispatch_alerta,
)
from app.intelligence.lifecycle.lifecycle_bridge import (
    LifecycleBridge,
    obter_lifecycle_bridge,
)


LOGGER = logging.getLogger(__name__)

AUTO_PROMOTION_ENGINE_VERSION = "1.1.0"

STATUS_OK = "OK"
STATUS_PARCIAL = "PARCIAL"
STATUS_SEM_PROMOCOES = "SEM_PROMOCOES"
STATUS_ERRO = "ERRO"

EVENTO_PROMOCAO = "VIROU_SUREBET"


def _agora_iso() -> str:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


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


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float.
    """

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
    """
    Converte um valor em inteiro não negativo.
    """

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
    """
    Retorna somente dicionários válidos.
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
    Retorna somente listas válidas.
    """

    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _possui_evento_promocao(
    item: dict[str, Any],
) -> bool:
    """
    Verifica se o item contém o evento
    VIROU_SUREBET.
    """

    eventos = _normalizar_lista(
        item.get(
            "events",
        )
    )

    for evento in eventos:
        evento_obj = _normalizar_objeto(
            evento,
        )

        nome = _normalizar_texto(
            evento_obj.get(
                "event",
            ),
            "",
        ).upper()

        if nome == EVENTO_PROMOCAO:
            return True

    watchlist_result = _normalizar_objeto(
        item.get(
            "watchlist_result",
        )
    )

    eventos_watchlist = _normalizar_lista(
        watchlist_result.get(
            "events",
        )
    )

    for evento in eventos_watchlist:
        evento_obj = _normalizar_objeto(
            evento,
        )

        nome = _normalizar_texto(
            evento_obj.get(
                "event",
            ),
            "",
        ).upper()

        if nome == EVENTO_PROMOCAO:
            return True

    return False


def _obter_near_result(
    item: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resultado Near associado à conversão.
    """

    direto = _normalizar_objeto(
        item.get(
            "near_result",
        )
    )

    if direto:
        return direto

    conversao = _normalizar_objeto(
        item.get(
            "conversion",
        )
    )

    return _normalizar_objeto(
        conversao.get(
            "near_result",
        )
    )


def _obter_watchlist_result(
    item: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtém o resultado da Watchlist associado.
    """

    direto = _normalizar_objeto(
        item.get(
            "watchlist_result",
        )
    )

    if direto:
        return direto

    conversao = _normalizar_objeto(
        item.get(
            "conversion",
        )
    )

    return _normalizar_objeto(
        conversao.get(
            "watchlist_result",
        )
    )


def _extrair_item_promocao(
    item: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrai campos relevantes da conversão.
    """

    near_result = _obter_near_result(
        item,
    )

    watchlist_result = _obter_watchlist_result(
        item,
    )

    near_metadata = _normalizar_objeto(
        near_result.get(
            "metadata",
        )
    )

    near_metrics = _normalizar_objeto(
        near_result.get(
            "metrics",
        )
    )

    watchlist_item = _normalizar_objeto(
        watchlist_result.get(
            "item",
        )
    )

    metadata_item = _normalizar_objeto(
        watchlist_item.get(
            "metadata",
        )
    )

    jogo_id = (
        item.get(
            "jogo_id",
        )
        or near_metadata.get(
            "jogo_id",
        )
        or watchlist_item.get(
            "jogo_id",
        )
    )

    surebet_id = (
        near_metadata.get(
            "surebet_id",
        )
        or watchlist_item.get(
            "surebet_id",
        )
    )

    mandante = _normalizar_texto(
        item.get(
            "mandante",
            near_metadata.get(
                "mandante",
                watchlist_item.get(
                    "mandante",
                ),
            ),
        )
    )

    visitante = _normalizar_texto(
        item.get(
            "visitante",
            near_metadata.get(
                "visitante",
                watchlist_item.get(
                    "visitante",
                ),
            ),
        )
    )

    mercado = _normalizar_texto(
        item.get(
            "mercado",
            near_metadata.get(
                "mercado",
                watchlist_item.get(
                    "mercado",
                    "h2h",
                ),
            ),
        ),
        "h2h",
    )

    soma_probabilidades = _normalizar_numero(
        near_metrics.get(
            "soma_probabilidades",
            watchlist_item.get(
                "soma_probabilidades",
                0.0,
            ),
        )
    )

    lucro_teorico = _normalizar_numero(
        near_metrics.get(
            "lucro_teorico_percentual",
            watchlist_item.get(
                "lucro_teorico_percentual",
                0.0,
            ),
        )
    )

    near_score = _normalizar_numero(
        near_result.get(
            "near_score",
            near_metrics.get(
                "near_score",
                watchlist_item.get(
                    "near_score",
                    0.0,
                ),
            ),
        )
    )

    chave = (
        item.get(
            "key",
        )
        or watchlist_result.get(
            "key",
        )
        or watchlist_item.get(
            "key",
        )
    )

    return {
        "key": chave,
        "jogo_id": jogo_id,
        "surebet_id": surebet_id,
        "mandante": mandante,
        "visitante": visitante,
        "mercado": mercado,
        "esporte": _normalizar_texto(
            near_metadata.get(
                "esporte",
                metadata_item.get(
                    "esporte",
                ),
            )
        ),
        "campeonato": _normalizar_texto(
            near_metadata.get(
                "campeonato",
                metadata_item.get(
                    "campeonato",
                ),
            )
        ),
        "inicio": near_metadata.get(
            "inicio",
            metadata_item.get(
                "inicio",
            ),
        ),
        "classification": _normalizar_texto(
            near_result.get(
                "classification",
                watchlist_item.get(
                    "classification",
                    "SUREBET",
                ),
            )
        ).upper(),
        "priority": _normalizar_texto(
            near_result.get(
                "priority",
                watchlist_item.get(
                    "priority",
                    "CRITICA",
                ),
            )
        ).upper(),
        "confidence": _normalizar_texto(
            near_result.get(
                "confidence",
                metadata_item.get(
                    "near_confidence",
                    "ALTA",
                ),
            )
        ).upper(),
        "near_score": near_score,
        "soma_probabilidades": soma_probabilidades,
        "lucro_teorico_percentual": lucro_teorico,
        "distancia_surebet": _normalizar_numero(
            near_metrics.get(
                "distancia_surebet",
                watchlist_item.get(
                    "distancia_surebet",
                    0.0,
                ),
            )
        ),
        "odds": deepcopy(
            _normalizar_lista(
                near_result.get(
                    "odds",
                    metadata_item.get(
                        "odds",
                        [],
                    ),
                )
            )
        ),
        "positive_factors": deepcopy(
            _normalizar_lista(
                near_result.get(
                    "positive_factors",
                    metadata_item.get(
                        "positive_factors",
                        [],
                    ),
                )
            )
        ),
        "attention_factors": deepcopy(
            _normalizar_lista(
                near_result.get(
                    "attention_factors",
                    metadata_item.get(
                        "attention_factors",
                        [],
                    ),
                )
            )
        ),
        "near_result": near_result,
        "watchlist_result": watchlist_result,
    }


def _calcular_alert_score(
    dados: dict[str, Any],
) -> float:
    """
    Calcula o score do alerta de promoção.
    """

    near_score = max(
        0.0,
        min(
            100.0,
            _normalizar_numero(
                dados.get(
                    "near_score",
                )
            ),
        ),
    )

    lucro = _normalizar_numero(
        dados.get(
            "lucro_teorico_percentual",
        )
    )

    bonus_lucro = max(
        0.0,
        min(
            10.0,
            lucro * 2.0,
        ),
    )

    return round(
        min(
            100.0,
            near_score * 0.9
            + bonus_lucro,
        ),
        2,
    )


def _montar_alerta_promocao(
    dados: dict[str, Any],
    *,
    channels: list[str],
) -> dict[str, Any]:
    """
    Monta um alerta compatível com o deduplicador
    e o Alert Dispatcher.
    """

    alert_score = _calcular_alert_score(
        dados,
    )

    mandante = dados[
        "mandante"
    ]

    visitante = dados[
        "visitante"
    ]

    lucro = _normalizar_numero(
        dados.get(
            "lucro_teorico_percentual",
        )
    )

    soma = _normalizar_numero(
        dados.get(
            "soma_probabilidades",
        )
    )

    reasons = [
        (
            "A oportunidade monitorada converteu "
            "para uma surebet real."
        ),
        (
            "A soma das probabilidades ficou "
            "abaixo de 1."
        ),
        (
            f"O lucro teórico atual é de "
            f"{lucro:.4f}%."
        ),
    ]

    reasons.extend(
        str(
            fator,
        )
        for fator in _normalizar_lista(
            dados.get(
                "positive_factors",
            )
        )
        if str(
            fator,
        ).strip()
    )

    return {
        "engine": "AUTO_PROMOTION_ENGINE",
        "engine_version": (
            AUTO_PROMOTION_ENGINE_VERSION
        ),
        "status": STATUS_OK,
        "generated_at": _agora_iso(),
        "alert": True,
        "alert_level": "CRITICO",
        "alert_score": alert_score,
        "decision": "ENTRAR_AGORA",
        "priority": "CRITICA",
        "confidence": dados[
            "confidence"
        ],
        "title": (
            "Near Surebet convertida em Surebet"
        ),
        "message": (
            f"{mandante} x {visitante} converteu "
            "para uma surebet real. Confirme as "
            "odds imediatamente antes da execução."
        ),
        "channels": channels,
        "reasons": reasons,
        "critical_reasons": [
            (
                "A oportunidade acabou de cruzar "
                "o limite matemático de arbitragem."
            )
        ],
        "metrics": {
            "near_score": dados[
                "near_score"
            ],
            "soma_probabilidades": soma,
            "lucro_teorico_percentual": lucro,
            "distancia_surebet": dados[
                "distancia_surebet"
            ],
        },
        "odds": deepcopy(
            dados[
                "odds"
            ]
        ),
        "metadata": {
            "promotion_key": dados[
                "key"
            ],
            "surebet_id": (
                dados[
                    "surebet_id"
                ]
                if dados[
                    "surebet_id"
                ]
                is not None
                else dados[
                    "jogo_id"
                ]
            ),
            "jogo_id": dados[
                "jogo_id"
            ],
            "mandante": mandante,
            "visitante": visitante,
            "mercado": dados[
                "mercado"
            ],
            "esporte": dados[
                "esporte"
            ],
            "campeonato": dados[
                "campeonato"
            ],
            "inicio": dados[
                "inicio"
            ],
            "source": "WATCHLIST_MONITOR",
            "promotion_event": EVENTO_PROMOCAO,
        },
        "attention_factors": deepcopy(
            dados[
                "attention_factors"
            ]
        ),
        "disclaimer": (
            "A promoção automática indica que a "
            "combinação cruzou o limite matemático "
            "de arbitragem. Ela não garante "
            "permanência das odds, aceitação das "
            "apostas ou lucro. Confirme todos os "
            "valores diretamente nas casas antes "
            "de executar."
        ),
    }


class AutoPromotionEngine:
    """
    Promove conversões da Watchlist para o fluxo
    operacional de alertas.

    Fluxo:

    Watchlist Monitor
    -> detecção de VIROU_SUREBET
    -> Lifecycle: promoção registrada
    -> alerta de promoção
    -> Lifecycle: alerta gerado
    -> deduplicador
    -> Lifecycle: alerta liberado ou bloqueado
    -> dispatcher
    -> Lifecycle: alerta despachado ou falhou
    -> dashboard ou outros canais
    """

    version = AUTO_PROMOTION_ENGINE_VERSION

    def __init__(
        self,
        *,
        channels: list[str] | None = None,
        antispam_habilitado: bool = True,
        dispatcher_habilitado: bool = True,
        lifecycle_bridge: LifecycleBridge | None = None,
        lifecycle_habilitado: bool = True,
    ) -> None:
        self.channels = [
            _normalizar_texto(
                canal,
                "",
            ).lower()
            for canal in (
                channels
                or [
                    "dashboard",
                ]
            )
            if _normalizar_texto(
                canal,
                "",
            )
        ]

        self.antispam_habilitado = bool(
            antispam_habilitado
        )

        self.dispatcher_habilitado = bool(
            dispatcher_habilitado
        )

        self.lifecycle_bridge = (
            lifecycle_bridge
            or obter_lifecycle_bridge()
        )

        self.lifecycle_habilitado = bool(
            lifecycle_habilitado
        )

        self._lock = threading.RLock()

        self._total_cycles = 0
        self._total_received = 0
        self._total_promoted = 0
        self._total_ignored = 0
        self._total_alerts_generated = 0
        self._total_alerts_released = 0
        self._total_alerts_blocked = 0
        self._total_alerts_dispatched = 0
        self._total_channel_sends = 0
        self._total_dispatch_failures = 0

        self._total_lifecycle_promotions = 0
        self._total_lifecycle_alert_events = 0
        self._total_lifecycle_not_found = 0
        self._total_lifecycle_errors = 0

        self._total_errors = 0

        self._last_result: dict[str, Any] | None = None
        self._last_error: str | None = None
        self._last_execution_at: str | None = None

    def _obter_itens(
        self,
        monitor_result: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """
        Extrai as conversões do resultado do monitor.
        """

        conversoes = [
            item
            for item in _normalizar_lista(
                monitor_result.get(
                    "conversions",
                )
            )
            if isinstance(
                item,
                dict,
            )
        ]

        if conversoes:
            return conversoes

        itens = [
            item
            for item in _normalizar_lista(
                monitor_result.get(
                    "items",
                )
            )
            if isinstance(
                item,
                dict,
            )
        ]

        return [
            item
            for item in itens
            if _possui_evento_promocao(
                item,
            )
        ]

    def _registrar_promocao_lifecycle(
        self,
        chave: Any,
        *,
        dados: dict[str, Any],
    ) -> dict[str, Any] | None:
        """
        Registra a promoção automática no Lifecycle
        sem interromper o Auto Promotion em caso de
        falha.
        """

        if not self.lifecycle_habilitado:
            return {
                "status": "DESABILITADO",
                "registered": False,
                "key": chave,
            }

        chave_normalizada = _normalizar_texto(
            chave,
            "",
        )

        if not chave_normalizada:
            self._total_lifecycle_not_found += 1

            return {
                "status": "NAO_ENCONTRADO",
                "registered": False,
                "key": None,
                "reason": (
                    "Chave da oportunidade não "
                    "informada."
                ),
            }

        try:
            resultado = (
                self.lifecycle_bridge
                .registrar_promocao(
                    chave_normalizada,
                    details={
                        "engine": (
                            "AUTO_PROMOTION_ENGINE"
                        ),
                        "engine_version": (
                            self.version
                        ),
                        "jogo_id": dados.get(
                            "jogo_id",
                        ),
                        "surebet_id": dados.get(
                            "surebet_id",
                        ),
                        "mandante": dados.get(
                            "mandante",
                        ),
                        "visitante": dados.get(
                            "visitante",
                        ),
                        "mercado": dados.get(
                            "mercado",
                        ),
                        "near_score": dados.get(
                            "near_score",
                        ),
                        "soma_probabilidades": (
                            dados.get(
                                "soma_probabilidades",
                            )
                        ),
                        "lucro_teorico_percentual": (
                            dados.get(
                                "lucro_teorico_percentual",
                            )
                        ),
                    },
                )
            )

            if resultado.get(
                "registered",
            ):
                self._total_lifecycle_promotions += 1

            elif resultado.get(
                "status",
            ) == "NAO_ENCONTRADO":
                self._total_lifecycle_not_found += 1

            return resultado

        except Exception as erro:
            self._total_lifecycle_errors += 1

            LOGGER.exception(
                "Erro ao registrar promoção no "
                "Lifecycle."
            )

            return {
                "status": STATUS_ERRO,
                "registered": False,
                "key": chave_normalizada,
                "error": str(
                    erro,
                ),
            }

    def _registrar_alerta_lifecycle(
        self,
        chave: Any,
        *,
        status: str,
        alerta: dict[str, Any],
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """
        Registra um estágio do alerta no Lifecycle.
        """

        if not self.lifecycle_habilitado:
            return {
                "status": "DESABILITADO",
                "registered": False,
                "key": chave,
            }

        chave_normalizada = _normalizar_texto(
            chave,
            "",
        )

        if not chave_normalizada:
            self._total_lifecycle_not_found += 1

            return {
                "status": "NAO_ENCONTRADO",
                "registered": False,
                "key": None,
                "reason": (
                    "Chave da oportunidade não "
                    "informada."
                ),
            }

        metadata_alerta = _normalizar_objeto(
            alerta.get(
                "metadata",
            )
        )

        alerta_id = (
            alerta.get(
                "alert_id",
            )
            or alerta.get(
                "id",
            )
            or metadata_alerta.get(
                "alert_id",
            )
            or metadata_alerta.get(
                "promotion_key",
            )
        )

        try:
            resultado = (
                self.lifecycle_bridge
                .registrar_alerta(
                    chave_normalizada,
                    alerta_id=alerta_id,
                    status=status,
                    canal=",".join(
                        self.channels
                    ),
                    details={
                        "engine": (
                            "AUTO_PROMOTION_ENGINE"
                        ),
                        "engine_version": (
                            self.version
                        ),
                        "alert_level": alerta.get(
                            "alert_level",
                        ),
                        "alert_score": alerta.get(
                            "alert_score",
                        ),
                        "decision": alerta.get(
                            "decision",
                        ),
                        "priority": alerta.get(
                            "priority",
                        ),
                        **deepcopy(
                            details or {},
                        ),
                    },
                )
            )

            if resultado.get(
                "registered",
            ):
                self._total_lifecycle_alert_events += 1

            elif resultado.get(
                "status",
            ) == "NAO_ENCONTRADO":
                self._total_lifecycle_not_found += 1

            return resultado

        except Exception as erro:
            self._total_lifecycle_errors += 1

            LOGGER.exception(
                "Erro ao registrar alerta no "
                "Lifecycle."
            )

            return {
                "status": STATUS_ERRO,
                "registered": False,
                "key": chave_normalizada,
                "error": str(
                    erro,
                ),
            }

    def processar(
        self,
        monitor_result: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Processa um ciclo completo do Watchlist
        Monitor.
        """

        if not isinstance(
            monitor_result,
            dict,
        ):
            raise TypeError(
                "monitor_result deve ser um "
                "dicionário."
            )

        itens = self._obter_itens(
            monitor_result,
        )

        total_recebido_monitor = (
            _normalizar_inteiro(
                monitor_result.get(
                    "total_processed",
                    len(
                        _normalizar_lista(
                            monitor_result.get(
                                "items",
                            )
                        )
                    ),
                )
            )
        )

        resultados: list[
            dict[str, Any]
        ] = []

        erros: list[
            dict[str, Any]
        ] = []

        promovidos = 0

        ignorados = max(
            0,
            total_recebido_monitor
            - len(
                itens,
            ),
        )

        alertas_gerados = 0
        alertas_liberados = 0
        alertas_bloqueados = 0
        alertas_despachados = 0
        envios_canais = 0
        falhas_dispatch = 0

        lifecycle_promocoes = 0
        lifecycle_alertas = 0
        lifecycle_nao_encontrados = 0
        lifecycle_erros = 0

        for indice, item in enumerate(
            itens,
        ):
            try:
                dados = _extrair_item_promocao(
                    item,
                )

                chave = dados.get(
                    "key",
                )

                if (
                    dados[
                        "classification"
                    ]
                    != "SUREBET"
                    or dados[
                        "soma_probabilidades"
                    ]
                    >= 1.0
                ):
                    ignorados += 1

                    resultados.append(
                        {
                            "promotion_index": indice,
                            "status": "IGNORADO",
                            "promoted": False,
                            "reason": (
                                "O item não atende aos "
                                "critérios matemáticos de "
                                "uma surebet."
                            ),
                            "key": chave,
                            "jogo_id": dados[
                                "jogo_id"
                            ],
                            "lifecycle": None,
                        }
                    )

                    continue

                lifecycle_promotion_result = (
                    self._registrar_promocao_lifecycle(
                        chave,
                        dados=dados,
                    )
                )

                if lifecycle_promotion_result:
                    if lifecycle_promotion_result.get(
                        "registered",
                    ):
                        lifecycle_promocoes += 1

                    if lifecycle_promotion_result.get(
                        "status",
                    ) == "NAO_ENCONTRADO":
                        lifecycle_nao_encontrados += 1

                    if lifecycle_promotion_result.get(
                        "status",
                    ) == STATUS_ERRO:
                        lifecycle_erros += 1

                alerta = _montar_alerta_promocao(
                    dados,
                    channels=self.channels,
                )

                alertas_gerados += 1

                lifecycle_alert_generated = (
                    self._registrar_alerta_lifecycle(
                        chave,
                        status="GERADO",
                        alerta=alerta,
                        details={
                            "promotion_index": indice,
                        },
                    )
                )

                if lifecycle_alert_generated:
                    if lifecycle_alert_generated.get(
                        "registered",
                    ):
                        lifecycle_alertas += 1

                    if lifecycle_alert_generated.get(
                        "status",
                    ) == "NAO_ENCONTRADO":
                        lifecycle_nao_encontrados += 1

                    if lifecycle_alert_generated.get(
                        "status",
                    ) == STATUS_ERRO:
                        lifecycle_erros += 1

                if self.antispam_habilitado:
                    dedup_result = (
                        processar_alerta_antispam(
                            alerta,
                        )
                    )

                else:
                    dedup_result = {
                        "deduplicator": (
                            "ALERT_DEDUPLICATOR"
                        ),
                        "version": "1.0.0",
                        "status": "DESABILITADO",
                        "emit": True,
                        "reason": (
                            "ANTISPAM_DESABILITADO"
                        ),
                        "release_reasons": [
                            "ANTISPAM_DESABILITADO",
                        ],
                        "alert": alerta,
                    }

                emit = bool(
                    dedup_result.get(
                        "emit",
                        False,
                    )
                )

                if emit:
                    alertas_liberados += 1
                    lifecycle_antispam_status = (
                        "LIBERADO"
                    )

                else:
                    alertas_bloqueados += 1
                    lifecycle_antispam_status = (
                        "BLOQUEADO"
                    )

                lifecycle_alert_antispam = (
                    self._registrar_alerta_lifecycle(
                        chave,
                        status=(
                            lifecycle_antispam_status
                        ),
                        alerta=alerta,
                        details={
                            "promotion_index": indice,
                            "deduplicator_status": (
                                dedup_result.get(
                                    "status",
                                )
                            ),
                            "deduplicator_reason": (
                                dedup_result.get(
                                    "reason",
                                )
                            ),
                            "release_reasons": (
                                deepcopy(
                                    _normalizar_lista(
                                        dedup_result.get(
                                            "release_reasons",
                                        )
                                    )
                                )
                            ),
                        },
                    )
                )

                if lifecycle_alert_antispam:
                    if lifecycle_alert_antispam.get(
                        "registered",
                    ):
                        lifecycle_alertas += 1

                    if lifecycle_alert_antispam.get(
                        "status",
                    ) == "NAO_ENCONTRADO":
                        lifecycle_nao_encontrados += 1

                    if lifecycle_alert_antispam.get(
                        "status",
                    ) == STATUS_ERRO:
                        lifecycle_erros += 1

                if (
                    emit
                    and self.dispatcher_habilitado
                ):
                    dispatch_result = (
                        dispatch_alerta(
                            alerta,
                        )
                    )

                    dispatch_realizado = bool(
                        dispatch_result.get(
                            "dispatched",
                            False,
                        )
                    )

                    total_sent = _normalizar_inteiro(
                        dispatch_result.get(
                            "total_sent",
                            0,
                        )
                    )

                    total_failed = (
                        _normalizar_inteiro(
                            dispatch_result.get(
                                "total_failed",
                                0,
                            )
                        )
                    )

                    if dispatch_realizado:
                        alertas_despachados += 1

                    envios_canais += total_sent
                    falhas_dispatch += total_failed

                    if (
                        dispatch_realizado
                        or total_sent > 0
                    ):
                        status_lifecycle_dispatch = (
                            "DESPACHADO"
                        )

                    else:
                        status_lifecycle_dispatch = (
                            "FALHOU"
                        )

                    lifecycle_alert_dispatch = (
                        self._registrar_alerta_lifecycle(
                            chave,
                            status=(
                                status_lifecycle_dispatch
                            ),
                            alerta=alerta,
                            details={
                                "promotion_index": indice,
                                "dispatcher_status": (
                                    dispatch_result.get(
                                        "status",
                                    )
                                ),
                                "dispatched": (
                                    dispatch_realizado
                                ),
                                "total_sent": total_sent,
                                "total_failed": (
                                    total_failed
                                ),
                            },
                        )
                    )

                    if lifecycle_alert_dispatch:
                        if (
                            lifecycle_alert_dispatch
                            .get(
                                "registered",
                            )
                        ):
                            lifecycle_alertas += 1

                        if (
                            lifecycle_alert_dispatch
                            .get(
                                "status",
                            )
                            == "NAO_ENCONTRADO"
                        ):
                            lifecycle_nao_encontrados += 1

                        if (
                            lifecycle_alert_dispatch
                            .get(
                                "status",
                            )
                            == STATUS_ERRO
                        ):
                            lifecycle_erros += 1

                elif emit:
                    dispatch_result = {
                        "dispatcher": (
                            "ALERT_DISPATCHER"
                        ),
                        "version": "1.0.0",
                        "status": "DESABILITADO",
                        "dispatched": False,
                        "total_sent": 0,
                        "total_failed": 0,
                    }

                    lifecycle_alert_dispatch = None

                else:
                    dispatch_result = {
                        "dispatcher": (
                            "ALERT_DISPATCHER"
                        ),
                        "version": "1.0.0",
                        "status": (
                            "BLOQUEADO_PELO_ANTISPAM"
                        ),
                        "dispatched": False,
                        "total_sent": 0,
                        "total_failed": 0,
                    }

                    lifecycle_alert_dispatch = None

                promovidos += 1

                resultados.append(
                    {
                        "promotion_index": indice,
                        "status": STATUS_OK,
                        "promoted": True,
                        "key": chave,
                        "jogo_id": dados[
                            "jogo_id"
                        ],
                        "mandante": dados[
                            "mandante"
                        ],
                        "visitante": dados[
                            "visitante"
                        ],
                        "mercado": dados[
                            "mercado"
                        ],
                        "alert": alerta,
                        "deduplication_result": (
                            dedup_result
                        ),
                        "dispatch_result": (
                            dispatch_result
                        ),
                        "lifecycle": {
                            "enabled": (
                                self.lifecycle_habilitado
                            ),
                            "promotion_result": (
                                lifecycle_promotion_result
                            ),
                            "alert_generated_result": (
                                lifecycle_alert_generated
                            ),
                            "antispam_result": (
                                lifecycle_alert_antispam
                            ),
                            "dispatch_result": (
                                lifecycle_alert_dispatch
                            ),
                        },
                    }
                )

            except Exception as erro:
                LOGGER.exception(
                    "Erro ao promover item da "
                    "Watchlist."
                )

                erros.append(
                    {
                        "promotion_index": indice,
                        "error": str(
                            erro,
                        ),
                    }
                )

        if erros and not promovidos:
            status = STATUS_ERRO

        elif (
            erros
            or falhas_dispatch > 0
            or lifecycle_erros > 0
        ):
            status = STATUS_PARCIAL

        elif promovidos == 0:
            status = STATUS_SEM_PROMOCOES

        else:
            status = STATUS_OK

        resultado = {
            "engine": "AUTO_PROMOTION_ENGINE",
            "version": self.version,
            "status": status,
            "generated_at": _agora_iso(),
            "received": total_recebido_monitor,
            "conversion_candidates": len(
                itens,
            ),
            "promoted": promovidos,
            "ignored": ignorados,
            "alerts_generated": alertas_gerados,
            "alerts_released": alertas_liberados,
            "alerts_blocked": alertas_bloqueados,
            "alerts_dispatched": (
                alertas_despachados
            ),
            "channel_sends": envios_canais,
            "dispatch_failures": (
                falhas_dispatch
            ),
            "lifecycle_enabled": (
                self.lifecycle_habilitado
            ),
            "lifecycle_promotions_registered": (
                lifecycle_promocoes
            ),
            "lifecycle_alert_events_registered": (
                lifecycle_alertas
            ),
            "lifecycle_not_found": (
                lifecycle_nao_encontrados
            ),
            "lifecycle_errors": (
                lifecycle_erros
            ),
            "errors": len(
                erros,
            ),
            "items": resultados,
            "error_items": erros,
        }

        with self._lock:
            self._total_cycles += 1

            self._total_received += (
                total_recebido_monitor
            )

            self._total_promoted += promovidos
            self._total_ignored += ignorados

            self._total_alerts_generated += (
                alertas_gerados
            )

            self._total_alerts_released += (
                alertas_liberados
            )

            self._total_alerts_blocked += (
                alertas_bloqueados
            )

            self._total_alerts_dispatched += (
                alertas_despachados
            )

            self._total_channel_sends += (
                envios_canais
            )

            self._total_dispatch_failures += (
                falhas_dispatch
            )

            self._total_errors += len(
                erros,
            )

            self._last_result = deepcopy(
                resultado,
            )

            self._last_execution_at = (
                resultado[
                    "generated_at"
                ]
            )

            self._last_error = (
                erros[
                    -1
                ][
                    "error"
                ]
                if erros
                else None
            )

        return resultado

    def processar_seguro(
        self,
        monitor_result: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Executa sem propagar falhas.
        """

        try:
            return self.processar(
                monitor_result,
            )

        except Exception as erro:
            LOGGER.exception(
                "Erro durante o Auto Promotion "
                "Engine."
            )

            with self._lock:
                self._total_cycles += 1
                self._total_errors += 1

                self._last_error = str(
                    erro,
                )

                self._last_execution_at = (
                    _agora_iso()
                )

            return {
                "engine": "AUTO_PROMOTION_ENGINE",
                "version": self.version,
                "status": STATUS_ERRO,
                "generated_at": _agora_iso(),
                "received": 0,
                "conversion_candidates": 0,
                "promoted": 0,
                "ignored": 0,
                "alerts_generated": 0,
                "alerts_released": 0,
                "alerts_blocked": 0,
                "alerts_dispatched": 0,
                "channel_sends": 0,
                "dispatch_failures": 0,
                "lifecycle_enabled": (
                    self.lifecycle_habilitado
                ),
                "lifecycle_promotions_registered": 0,
                "lifecycle_alert_events_registered": 0,
                "lifecycle_not_found": 0,
                "lifecycle_errors": 0,
                "errors": 1,
                "items": [],
                "error_items": [
                    {
                        "error": str(
                            erro,
                        ),
                    }
                ],
            }

    def ultimo_resultado(
        self,
    ) -> dict[str, Any] | None:
        """
        Retorna o último resultado processado.
        """

        with self._lock:
            return deepcopy(
                self._last_result,
            )

    def stats(
        self,
    ) -> dict[str, Any]:
        """
        Retorna estatísticas acumuladas.
        """

        with self._lock:
            return {
                "version": self.version,
                "configuration": {
                    "channels": list(
                        self.channels,
                    ),
                    "antispam_enabled": (
                        self.antispam_habilitado
                    ),
                    "dispatcher_enabled": (
                        self.dispatcher_habilitado
                    ),
                    "lifecycle_enabled": (
                        self.lifecycle_habilitado
                    ),
                },
                "statistics": {
                    "total_cycles": (
                        self._total_cycles
                    ),
                    "total_received": (
                        self._total_received
                    ),
                    "total_promoted": (
                        self._total_promoted
                    ),
                    "total_ignored": (
                        self._total_ignored
                    ),
                    "total_alerts_generated": (
                        self._total_alerts_generated
                    ),
                    "total_alerts_released": (
                        self._total_alerts_released
                    ),
                    "total_alerts_blocked": (
                        self._total_alerts_blocked
                    ),
                    "total_alerts_dispatched": (
                        self._total_alerts_dispatched
                    ),
                    "total_channel_sends": (
                        self._total_channel_sends
                    ),
                    "total_dispatch_failures": (
                        self._total_dispatch_failures
                    ),
                    "total_lifecycle_promotions": (
                        self._total_lifecycle_promotions
                    ),
                    "total_lifecycle_alert_events": (
                        self._total_lifecycle_alert_events
                    ),
                    "total_lifecycle_not_found": (
                        self._total_lifecycle_not_found
                    ),
                    "total_lifecycle_errors": (
                        self._total_lifecycle_errors
                    ),
                    "total_errors": (
                        self._total_errors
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
                "lifecycle_bridge": (
                    self.lifecycle_bridge.stats()
                    if self.lifecycle_habilitado
                    else None
                ),
            }


_AUTO_PROMOTION_ENGINE = (
    AutoPromotionEngine()
)


def obter_auto_promotion_engine(
) -> AutoPromotionEngine:
    """
    Retorna a instância global.
    """

    return _AUTO_PROMOTION_ENGINE


def processar_promocoes_automaticas(
    monitor_result: dict[str, Any],
) -> dict[str, Any]:
    """
    Processa as conversões usando a instância
    global.
    """

    return (
        _AUTO_PROMOTION_ENGINE
        .processar_seguro(
            monitor_result,
        )
    )


def obter_status_auto_promotion_engine(
) -> dict[str, Any]:
    """
    Retorna o status global.
    """

    return (
        _AUTO_PROMOTION_ENGINE
        .stats()
    )


def obter_ultima_promocao_automatica(
) -> dict[str, Any] | None:
    """
    Retorna o último resultado global.
    """

    return (
        _AUTO_PROMOTION_ENGINE
        .ultimo_resultado()
    )