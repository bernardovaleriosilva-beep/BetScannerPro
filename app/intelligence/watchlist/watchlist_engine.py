from __future__ import annotations

import logging
from copy import deepcopy
from typing import Any

from app.intelligence.lifecycle.lifecycle_bridge import (
    ORIGEM_WATCHLIST,
    LifecycleBridge,
    obter_lifecycle_bridge,
)
from app.intelligence.watchlist.watchlist_statistics import (
    WatchlistStatistics,
)
from app.intelligence.watchlist.watchlist_storage import (
    WatchlistStorage,
    criar_chave_watchlist,
    obter_watchlist_storage,
)


LOGGER = logging.getLogger(__name__)

WATCHLIST_ENGINE_VERSION = "1.1.0"

STATUS_OK = "OK"
STATUS_ERRO = "ERRO"

CLASSIFICATION_ORDER = {
    "DADOS_INSUFICIENTES": 0,
    "IGNORAR": 1,
    "OBSERVAR": 2,
    "PROXIMA": 3,
    "MUITO_PROXIMA": 4,
    "QUASE_PRONTA": 5,
    "SUREBET": 6,
}

PRIORITY_ORDER = {
    "SEM_DADOS": 0,
    "BAIXA": 1,
    "NORMAL": 2,
    "ALTA": 3,
    "URGENTE": 4,
    "CRITICA": 5,
}


def _texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _numero(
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


def _objeto(
    valor: Any,
) -> dict[str, Any]:
    if isinstance(
        valor,
        dict,
    ):
        return valor

    return {}


def _lista(
    valor: Any,
) -> list[Any]:
    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _extrair_dados(
    resultado_near: dict[str, Any],
) -> dict[str, Any]:
    metadata = _objeto(
        resultado_near.get(
            "metadata",
        )
    )

    metrics = _objeto(
        resultado_near.get(
            "metrics",
        )
    )

    jogo_id = metadata.get(
        "jogo_id",
        resultado_near.get(
            "jogo_id",
        ),
    )

    mercado = _texto(
        metadata.get(
            "mercado",
            resultado_near.get(
                "mercado",
                "SEM_DADOS",
            ),
        )
    )

    return {
        "key": criar_chave_watchlist(
            jogo_id=jogo_id,
            mercado=mercado,
        ),
        "jogo_id": jogo_id,
        "surebet_id": metadata.get(
            "surebet_id",
            resultado_near.get(
                "surebet_id",
            ),
        ),
        "mandante": _texto(
            metadata.get(
                "mandante",
                resultado_near.get(
                    "mandante",
                ),
            )
        ),
        "visitante": _texto(
            metadata.get(
                "visitante",
                resultado_near.get(
                    "visitante",
                ),
            )
        ),
        "mercado": mercado,
        "classification": _texto(
            resultado_near.get(
                "classification",
                "DADOS_INSUFICIENTES",
            )
        ).upper(),
        "priority": _texto(
            resultado_near.get(
                "priority",
                "SEM_DADOS",
            )
        ).upper(),
        "near_score": _numero(
            resultado_near.get(
                "near_score",
                metrics.get(
                    "near_score",
                    0.0,
                ),
            )
        ),
        "soma_probabilidades": _numero(
            metrics.get(
                "soma_probabilidades",
                resultado_near.get(
                    "soma_probabilidades",
                    0.0,
                ),
            )
        ),
        "lucro_teorico_percentual": _numero(
            metrics.get(
                "lucro_teorico_percentual",
                resultado_near.get(
                    "lucro_teorico_percentual",
                    0.0,
                ),
            )
        ),
        "distancia_surebet": _numero(
            metrics.get(
                "distancia_surebet",
                resultado_near.get(
                    "distancia_surebet",
                    0.0,
                ),
            )
        ),
        "active": bool(
            resultado_near.get(
                "monitor",
                False,
            )
        ),
        "metadata": {
            **metadata,
            "near_status": resultado_near.get(
                "status",
            ),
            "near_confidence": resultado_near.get(
                "confidence",
            ),
            "near_summary": resultado_near.get(
                "summary",
            ),
            "odds": deepcopy(
                _lista(
                    resultado_near.get(
                        "odds",
                    )
                )
            ),
            "positive_factors": deepcopy(
                _lista(
                    resultado_near.get(
                        "positive_factors",
                    )
                )
            ),
            "attention_factors": deepcopy(
                _lista(
                    resultado_near.get(
                        "attention_factors",
                    )
                )
            ),
        },
    }


def _detectar_eventos(
    anterior: dict[str, Any],
    atual: dict[str, Any],
    score_delta_minimo: float,
) -> list[dict[str, Any]]:
    eventos: list[dict[str, Any]] = []

    score_anterior = _numero(
        anterior.get(
            "near_score",
        )
    )

    score_atual = _numero(
        atual.get(
            "near_score",
        )
    )

    delta = (
        score_atual
        - score_anterior
    )

    if delta >= score_delta_minimo:
        eventos.append({
            "event": "SCORE_MELHOROU",
            "details": {
                "previous": score_anterior,
                "current": score_atual,
                "delta": delta,
            },
        })

    elif delta <= -score_delta_minimo:
        eventos.append({
            "event": "SCORE_PIOROU",
            "details": {
                "previous": score_anterior,
                "current": score_atual,
                "delta": delta,
            },
        })

    classificacao_anterior = _texto(
        anterior.get(
            "classification",
        ),
        "DADOS_INSUFICIENTES",
    ).upper()

    classificacao_atual = _texto(
        atual.get(
            "classification",
        ),
        "DADOS_INSUFICIENTES",
    ).upper()

    ordem_anterior = CLASSIFICATION_ORDER.get(
        classificacao_anterior,
        0,
    )

    ordem_atual = CLASSIFICATION_ORDER.get(
        classificacao_atual,
        0,
    )

    if ordem_atual > ordem_anterior:
        eventos.append({
            "event": "CLASSIFICACAO_MELHOROU",
            "details": {
                "previous": classificacao_anterior,
                "current": classificacao_atual,
            },
        })

    elif ordem_atual < ordem_anterior:
        eventos.append({
            "event": "CLASSIFICACAO_PIOROU",
            "details": {
                "previous": classificacao_anterior,
                "current": classificacao_atual,
            },
        })

    if (
        classificacao_anterior != "SUREBET"
        and classificacao_atual == "SUREBET"
    ):
        eventos.append({
            "event": "VIROU_SUREBET",
            "details": {
                "previous": classificacao_anterior,
                "current": classificacao_atual,
                "near_score": score_atual,
                "soma_probabilidades": atual.get(
                    "soma_probabilidades",
                ),
                "lucro_teorico_percentual": atual.get(
                    "lucro_teorico_percentual",
                ),
            },
        })

    elif (
        classificacao_anterior == "SUREBET"
        and classificacao_atual != "SUREBET"
    ):
        eventos.append({
            "event": "DEIXOU_SUREBET",
            "details": {
                "previous": classificacao_anterior,
                "current": classificacao_atual,
            },
        })

    prioridade_anterior = _texto(
        anterior.get(
            "priority",
        ),
        "SEM_DADOS",
    ).upper()

    prioridade_atual = _texto(
        atual.get(
            "priority",
        ),
        "SEM_DADOS",
    ).upper()

    ordem_prioridade_anterior = (
        PRIORITY_ORDER.get(
            prioridade_anterior,
            0,
        )
    )

    ordem_prioridade_atual = (
        PRIORITY_ORDER.get(
            prioridade_atual,
            0,
        )
    )

    if (
        ordem_prioridade_atual
        > ordem_prioridade_anterior
    ):
        eventos.append({
            "event": "PRIORIDADE_SUBIU",
            "details": {
                "previous": prioridade_anterior,
                "current": prioridade_atual,
            },
        })

    elif (
        ordem_prioridade_atual
        < ordem_prioridade_anterior
    ):
        eventos.append({
            "event": "PRIORIDADE_CAIU",
            "details": {
                "previous": prioridade_anterior,
                "current": prioridade_atual,
            },
        })

    if (
        not bool(
            anterior.get(
                "active",
            )
        )
        and bool(
            atual.get(
                "active",
            )
        )
    ):
        eventos.append({
            "event": "ITEM_REATIVADO",
            "details": {},
        })

    elif (
        bool(
            anterior.get(
                "active",
            )
        )
        and not bool(
            atual.get(
                "active",
            )
        )
    ):
        eventos.append({
            "event": "ITEM_DESATIVADO",
            "details": {
                "reason": (
                    "A oportunidade deixou de ser "
                    "monitorável."
                )
            },
        })

    return eventos


class WatchlistEngine:
    """
    Gerencia a criação e a atualização de
    oportunidades monitoráveis.

    A partir da versão 1.1.0, cada resultado
    processado também é sincronizado com o
    Opportunity Lifecycle por meio do
    Lifecycle Bridge.
    """

    version = WATCHLIST_ENGINE_VERSION

    def __init__(
        self,
        *,
        storage: WatchlistStorage | None = None,
        lifecycle_bridge: LifecycleBridge | None = None,
        score_delta_minimo: float = 2.0,
        desativar_nao_monitoraveis: bool = True,
        sincronizar_lifecycle: bool = True,
    ) -> None:
        self.storage = (
            storage
            or obter_watchlist_storage()
        )

        self.lifecycle_bridge = (
            lifecycle_bridge
            or obter_lifecycle_bridge()
        )

        self.score_delta_minimo = max(
            0.0,
            _numero(
                score_delta_minimo,
                2.0,
            ),
        )

        self.desativar_nao_monitoraveis = bool(
            desativar_nao_monitoraveis
        )

        self.sincronizar_lifecycle = bool(
            sincronizar_lifecycle
        )

        self._total_processed = 0
        self._total_created = 0
        self._total_updated = 0
        self._total_deactivated = 0
        self._total_converted = 0
        self._total_events = 0

        self._total_lifecycle_sync = 0
        self._total_lifecycle_created = 0
        self._total_lifecycle_updated = 0
        self._total_lifecycle_expired = 0
        self._lifecycle_errors = 0

        self._errors = 0

    def _registrar_evento(
        self,
        chave: str,
        evento: dict[str, Any],
    ) -> None:
        item = self.storage._items.get(  # noqa: SLF001
            chave,
        )

        if item is None:
            return

        item.add_event(
            evento.get(
                "event",
                "ITEM_ATUALIZADO",
            ),
            **_objeto(
                evento.get(
                    "details",
                )
            ),
        )

        self.storage._limitar_historico(  # noqa: SLF001
            item,
        )

    def _sincronizar_lifecycle(
        self,
        resultado_watchlist: dict[str, Any],
    ) -> dict[str, Any] | None:
        """
        Envia o resultado da Watchlist ao
        Lifecycle Bridge.

        Falhas no Lifecycle não interrompem o
        processamento principal da Watchlist.
        """

        if not self.sincronizar_lifecycle:
            return None

        resultado = (
            self.lifecycle_bridge
            .processar_watchlist_seguro(
                resultado_watchlist,
                origem=ORIGEM_WATCHLIST,
            )
        )

        if resultado.get(
            "synced",
        ):
            self._total_lifecycle_sync += 1

        if resultado.get(
            "created",
        ):
            self._total_lifecycle_created += 1

        if resultado.get(
            "updated",
        ):
            self._total_lifecycle_updated += 1

        if resultado.get(
            "expired",
        ):
            self._total_lifecycle_expired += 1

        if resultado.get(
            "status",
        ) == STATUS_ERRO:
            self._lifecycle_errors += 1

        return resultado

    def _finalizar_resultado(
        self,
        resultado: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Adiciona ao resultado público as
        informações da sincronização Lifecycle.
        """

        lifecycle_result = (
            self._sincronizar_lifecycle(
                resultado,
            )
        )

        resultado[
            "lifecycle_sync_enabled"
        ] = self.sincronizar_lifecycle

        resultado[
            "lifecycle_result"
        ] = lifecycle_result

        resultado[
            "lifecycle_synced"
        ] = bool(
            lifecycle_result
            and lifecycle_result.get(
                "synced",
            )
        )

        return resultado

    def processar(
        self,
        resultado_near: dict[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(
            resultado_near,
            dict,
        ):
            raise TypeError(
                "resultado_near deve ser "
                "um dicionário."
            )

        self._total_processed += 1

        dados = _extrair_dados(
            resultado_near,
        )

        chave = dados[
            "key"
        ]

        anterior = self.storage.obter(
            chave,
        )

        if anterior is None:
            if (
                not dados[
                    "active"
                ]
                and self.desativar_nao_monitoraveis
            ):
                resultado_ignorado = {
                    "engine": "WATCHLIST_ENGINE",
                    "version": self.version,
                    "status": STATUS_OK,
                    "action": "IGNORADO",
                    "created": False,
                    "updated": False,
                    "deactivated": False,
                    "key": chave,
                    "events": [],
                    "item": None,
                    "reason": (
                        "A oportunidade não está "
                        "marcada para monitoramento."
                    ),
                }

                return self._finalizar_resultado(
                    resultado_ignorado,
                )

            criado = self.storage.adicionar_dict(
                dados,
            )

            self._total_created += 1

            evento = {
                "event": "ITEM_ADICIONADO",
                "details": {
                    "classification": dados[
                        "classification"
                    ],
                    "priority": dados[
                        "priority"
                    ],
                    "near_score": dados[
                        "near_score"
                    ],
                },
            }

            self._registrar_evento(
                chave,
                evento,
            )

            self._total_events += 1

            resultado_criado = {
                "engine": "WATCHLIST_ENGINE",
                "version": self.version,
                "status": STATUS_OK,
                "action": "CRIADO",
                "created": True,
                "updated": False,
                "deactivated": False,
                "key": chave,
                "events": [
                    evento,
                ],
                "item": self.storage.obter(
                    chave,
                ),
                "storage_result": criado,
            }

            return self._finalizar_resultado(
                resultado_criado,
            )

        eventos = _detectar_eventos(
            anterior,
            dados,
            self.score_delta_minimo,
        )

        atualizado = self.storage.atualizar(
            chave,
            {
                "jogo_id": dados[
                    "jogo_id"
                ],
                "surebet_id": dados[
                    "surebet_id"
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
                "classification": dados[
                    "classification"
                ],
                "priority": dados[
                    "priority"
                ],
                "near_score": dados[
                    "near_score"
                ],
                "soma_probabilidades": dados[
                    "soma_probabilidades"
                ],
                "lucro_teorico_percentual": (
                    dados[
                        "lucro_teorico_percentual"
                    ]
                ),
                "distancia_surebet": dados[
                    "distancia_surebet"
                ],
                "active": dados[
                    "active"
                ],
                "metadata": dados[
                    "metadata"
                ],
            },
            event="ITEM_ATUALIZADO",
        )

        self._total_updated += 1

        for evento in eventos:
            self._registrar_evento(
                chave,
                evento,
            )

        desativado = False
        resultado_desativacao: (
            dict[str, Any] | None
        ) = None

        if (
            self.desativar_nao_monitoraveis
            and not dados[
                "active"
            ]
        ):
            resultado_desativacao = (
                self.storage.desativar(
                    chave,
                    reason=(
                        "A oportunidade deixou "
                        "de ser monitorável."
                    ),
                )
            )

            desativado = bool(
                resultado_desativacao.get(
                    "deactivated",
                )
            )

            if desativado:
                self._total_deactivated += 1

        if any(
            evento.get(
                "event",
            ) == "VIROU_SUREBET"
            for evento in eventos
        ):
            self._total_converted += 1

        self._total_events += len(
            eventos,
        )

        resultado_atualizado = {
            "engine": "WATCHLIST_ENGINE",
            "version": self.version,
            "status": STATUS_OK,
            "action": (
                "ATUALIZADO"
                if atualizado.get(
                    "changed",
                )
                else "SEM_MUDANCA"
            ),
            "created": False,
            "updated": True,
            "deactivated": desativado,
            "key": chave,
            "events": eventos,
            "changed_fields": atualizado.get(
                "changed_fields",
                {},
            ),
            "item": self.storage.obter(
                chave,
            ),
            "deactivation_result": (
                resultado_desativacao
            ),
        }

        return self._finalizar_resultado(
            resultado_atualizado,
        )

    def processar_seguro(
        self,
        resultado_near: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            return self.processar(
                resultado_near,
            )

        except Exception as erro:
            self._errors += 1

            LOGGER.exception(
                "Erro durante o processamento "
                "da Watchlist."
            )

            return {
                "engine": "WATCHLIST_ENGINE",
                "version": self.version,
                "status": STATUS_ERRO,
                "action": "ERRO",
                "created": False,
                "updated": False,
                "deactivated": False,
                "key": None,
                "events": [],
                "item": None,
                "lifecycle_sync_enabled": (
                    self.sincronizar_lifecycle
                ),
                "lifecycle_synced": False,
                "lifecycle_result": None,
                "error": str(
                    erro,
                ),
            }

    def processar_lote(
        self,
        near_batch_result: (
            dict[str, Any] | list[Any]
        ),
    ) -> dict[str, Any]:
        if isinstance(
            near_batch_result,
            dict,
        ):
            itens = _lista(
                near_batch_result.get(
                    "items",
                )
            )

        elif isinstance(
            near_batch_result,
            list,
        ):
            itens = near_batch_result

        else:
            raise TypeError(
                "near_batch_result deve ser um "
                "dicionário ou uma lista."
            )

        resultados: list[
            dict[str, Any]
        ] = []

        eventos: list[
            dict[str, Any]
        ] = []

        total_criados = 0
        total_atualizados = 0
        total_desativados = 0
        total_convertidos = 0
        total_erros = 0

        total_lifecycle_synced = 0
        total_lifecycle_created = 0
        total_lifecycle_updated = 0
        total_lifecycle_expired = 0
        total_lifecycle_errors = 0

        for indice, item in enumerate(
            itens,
        ):
            resultado = self.processar_seguro(
                item,
            )

            resultado[
                "batch_index"
            ] = indice

            resultados.append(
                resultado,
            )

            total_criados += int(
                bool(
                    resultado.get(
                        "created",
                    )
                )
            )

            total_atualizados += int(
                bool(
                    resultado.get(
                        "updated",
                    )
                )
            )

            total_desativados += int(
                bool(
                    resultado.get(
                        "deactivated",
                    )
                )
            )

            total_erros += int(
                resultado.get(
                    "status",
                )
                == STATUS_ERRO
            )

            lifecycle_result = _objeto(
                resultado.get(
                    "lifecycle_result",
                )
            )

            total_lifecycle_synced += int(
                bool(
                    resultado.get(
                        "lifecycle_synced",
                    )
                )
            )

            total_lifecycle_created += int(
                bool(
                    lifecycle_result.get(
                        "created",
                    )
                )
            )

            total_lifecycle_updated += int(
                bool(
                    lifecycle_result.get(
                        "updated",
                    )
                )
            )

            total_lifecycle_expired += int(
                bool(
                    lifecycle_result.get(
                        "expired",
                    )
                )
            )

            total_lifecycle_errors += int(
                lifecycle_result.get(
                    "status",
                )
                == STATUS_ERRO
            )

            for evento in _lista(
                resultado.get(
                    "events",
                )
            ):
                evento_publico = deepcopy(
                    evento,
                )

                evento_publico[
                    "key"
                ] = resultado.get(
                    "key",
                )

                evento_publico[
                    "batch_index"
                ] = indice

                eventos.append(
                    evento_publico,
                )

                if (
                    evento.get(
                        "event",
                    )
                    == "VIROU_SUREBET"
                ):
                    total_convertidos += 1

        return {
            "engine": "WATCHLIST_ENGINE_BATCH",
            "version": self.version,
            "status": (
                STATUS_ERRO
                if (
                    total_erros
                    == len(
                        resultados,
                    )
                    and resultados
                )
                else STATUS_OK
            ),
            "total_received": len(
                itens,
            ),
            "total_processed": len(
                resultados,
            ),
            "total_created": total_criados,
            "total_updated": total_atualizados,
            "total_deactivated": (
                total_desativados
            ),
            "total_converted_to_surebet": (
                total_convertidos
            ),
            "total_errors": total_erros,
            "lifecycle_sync_enabled": (
                self.sincronizar_lifecycle
            ),
            "total_lifecycle_synced": (
                total_lifecycle_synced
            ),
            "total_lifecycle_created": (
                total_lifecycle_created
            ),
            "total_lifecycle_updated": (
                total_lifecycle_updated
            ),
            "total_lifecycle_expired": (
                total_lifecycle_expired
            ),
            "total_lifecycle_errors": (
                total_lifecycle_errors
            ),
            "events": eventos,
            "items": resultados,
            "watchlist_statistics": (
                WatchlistStatistics(
                    self.storage,
                ).gerar()
            ),
        }

    def stats(
        self,
    ) -> dict[str, Any]:
        return {
            "version": self.version,
            "total_processed": (
                self._total_processed
            ),
            "total_created": (
                self._total_created
            ),
            "total_updated": (
                self._total_updated
            ),
            "total_deactivated": (
                self._total_deactivated
            ),
            "total_converted_to_surebet": (
                self._total_converted
            ),
            "total_events": (
                self._total_events
            ),
            "errors": self._errors,
            "score_delta_minimo": (
                self.score_delta_minimo
            ),
            "desativar_nao_monitoraveis": (
                self.desativar_nao_monitoraveis
            ),
            "sincronizar_lifecycle": (
                self.sincronizar_lifecycle
            ),
            "total_lifecycle_sync": (
                self._total_lifecycle_sync
            ),
            "total_lifecycle_created": (
                self._total_lifecycle_created
            ),
            "total_lifecycle_updated": (
                self._total_lifecycle_updated
            ),
            "total_lifecycle_expired": (
                self._total_lifecycle_expired
            ),
            "lifecycle_errors": (
                self._lifecycle_errors
            ),
            "storage": self.storage.stats(),
            "lifecycle_bridge": (
                self.lifecycle_bridge.stats()
                if self.sincronizar_lifecycle
                else None
            ),
        }


_WATCHLIST_ENGINE = WatchlistEngine()


def obter_watchlist_engine(
) -> WatchlistEngine:
    return _WATCHLIST_ENGINE


def processar_near_watchlist(
    resultado_near: dict[str, Any],
) -> dict[str, Any]:
    return (
        _WATCHLIST_ENGINE
        .processar_seguro(
            resultado_near,
        )
    )


def processar_nears_watchlist(
    near_batch_result: (
        dict[str, Any] | list[Any]
    ),
) -> dict[str, Any]:
    return (
        _WATCHLIST_ENGINE
        .processar_lote(
            near_batch_result,
        )
    )


def obter_status_watchlist_engine(
) -> dict[str, Any]:
    return (
        _WATCHLIST_ENGINE
        .stats()
    )