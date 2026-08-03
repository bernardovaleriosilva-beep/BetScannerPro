from __future__ import annotations

import logging
import threading
from copy import deepcopy
from typing import Any

from app.intelligence.lifecycle.opportunity_lifecycle import (
    ESTADO_DESCOBERTA,
    ESTADO_DESCARTADA,
    ESTADO_EXECUTADA,
    ESTADO_EXPIRADA,
    ESTADO_MUITO_PROXIMA,
    ESTADO_OBSERVAR,
    ESTADO_QUASE_PRONTA,
    ESTADO_SUREBET,
    EVENTO_ALERTA_ENVIADO,
    OpportunityLifecycleEngine,
    obter_opportunity_lifecycle_engine,
)


LOGGER = logging.getLogger(__name__)

LIFECYCLE_BRIDGE_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_CRIADO = "CRIADO"
STATUS_ATUALIZADO = "ATUALIZADO"
STATUS_IGNORADO = "IGNORADO"
STATUS_NAO_ENCONTRADO = "NAO_ENCONTRADO"
STATUS_ERRO = "ERRO"

ORIGEM_WATCHLIST = "WATCHLIST"
ORIGEM_WATCHLIST_MONITOR = "WATCHLIST_MONITOR"
ORIGEM_AUTO_PROMOTION = "AUTO_PROMOTION"
ORIGEM_ALERT_ENGINE = "ALERT_ENGINE"
ORIGEM_DISPATCHER = "DISPATCHER"
ORIGEM_SCHEDULER = "SCHEDULER"
ORIGEM_MANUAL = "MANUAL"

EVENTO_WATCHLIST_ITEM_ADICIONADO = (
    "WATCHLIST_ITEM_ADICIONADO"
)
EVENTO_WATCHLIST_ITEM_ATUALIZADO = (
    "WATCHLIST_ITEM_ATUALIZADO"
)
EVENTO_WATCHLIST_ITEM_REATIVADO = (
    "WATCHLIST_ITEM_REATIVADO"
)
EVENTO_WATCHLIST_ITEM_DESATIVADO = (
    "WATCHLIST_ITEM_DESATIVADO"
)
EVENTO_WATCHLIST_SCORE_MELHOROU = (
    "WATCHLIST_SCORE_MELHOROU"
)
EVENTO_WATCHLIST_SCORE_PIOROU = (
    "WATCHLIST_SCORE_PIOROU"
)
EVENTO_WATCHLIST_CLASSIFICACAO_MELHOROU = (
    "WATCHLIST_CLASSIFICACAO_MELHOROU"
)
EVENTO_WATCHLIST_CLASSIFICACAO_PIOROU = (
    "WATCHLIST_CLASSIFICACAO_PIOROU"
)
EVENTO_WATCHLIST_PRIORIDADE_SUBIU = (
    "WATCHLIST_PRIORIDADE_SUBIU"
)
EVENTO_WATCHLIST_PRIORIDADE_CAIU = (
    "WATCHLIST_PRIORIDADE_CAIU"
)
EVENTO_WATCHLIST_VIROU_SUREBET = (
    "WATCHLIST_VIROU_SUREBET"
)
EVENTO_WATCHLIST_DEIXOU_SUREBET = (
    "WATCHLIST_DEIXOU_SUREBET"
)
EVENTO_PROMOCAO_AUTOMATICA = (
    "PROMOCAO_AUTOMATICA"
)
EVENTO_ALERTA_GERADO = "ALERTA_GERADO"
EVENTO_ALERTA_LIBERADO = "ALERTA_LIBERADO"
EVENTO_ALERTA_BLOQUEADO = "ALERTA_BLOQUEADO"
EVENTO_ALERTA_DESPACHADO = "ALERTA_DESPACHADO"
EVENTO_ALERTA_FALHOU = "ALERTA_FALHOU"

CLASSIFICACAO_PARA_ESTADO: dict[str, str] = {
    "DADOS_INSUFICIENTES": ESTADO_DESCOBERTA,
    "IGNORAR": ESTADO_DESCOBERTA,
    "DESCOBERTA": ESTADO_DESCOBERTA,
    "OBSERVAR": ESTADO_OBSERVAR,
    "PROXIMA": ESTADO_OBSERVAR,
    "MUITO_PROXIMA": ESTADO_MUITO_PROXIMA,
    "QUASE_PRONTA": ESTADO_QUASE_PRONTA,
    "SUREBET": ESTADO_SUREBET,
    "EXECUTADA": ESTADO_EXECUTADA,
    "EXPIRADA": ESTADO_EXPIRADA,
    "DESCARTADA": ESTADO_DESCARTADA,
}

WATCHLIST_EVENT_MAP: dict[str, str] = {
    "ITEM_ADICIONADO": (
        EVENTO_WATCHLIST_ITEM_ADICIONADO
    ),
    "ITEM_ATUALIZADO": (
        EVENTO_WATCHLIST_ITEM_ATUALIZADO
    ),
    "ITEM_REATIVADO": (
        EVENTO_WATCHLIST_ITEM_REATIVADO
    ),
    "ITEM_DESATIVADO": (
        EVENTO_WATCHLIST_ITEM_DESATIVADO
    ),
    "SCORE_MELHOROU": (
        EVENTO_WATCHLIST_SCORE_MELHOROU
    ),
    "SCORE_PIOROU": (
        EVENTO_WATCHLIST_SCORE_PIOROU
    ),
    "CLASSIFICACAO_MELHOROU": (
        EVENTO_WATCHLIST_CLASSIFICACAO_MELHOROU
    ),
    "CLASSIFICACAO_PIOROU": (
        EVENTO_WATCHLIST_CLASSIFICACAO_PIOROU
    ),
    "PRIORIDADE_SUBIU": (
        EVENTO_WATCHLIST_PRIORIDADE_SUBIU
    ),
    "PRIORIDADE_CAIU": (
        EVENTO_WATCHLIST_PRIORIDADE_CAIU
    ),
    "VIROU_SUREBET": (
        EVENTO_WATCHLIST_VIROU_SUREBET
    ),
    "DEIXOU_SUREBET": (
        EVENTO_WATCHLIST_DEIXOU_SUREBET
    ),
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


def _inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
    try:
        return int(
            float(
                valor,
            )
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


def _normalizar_origem(
    origem: Any,
) -> str:
    return _texto(
        origem,
        ORIGEM_MANUAL,
    ).upper()


def _classificacao_para_estado(
    classificacao: Any,
) -> str:
    classificacao_normalizada = _texto(
        classificacao,
        "DADOS_INSUFICIENTES",
    ).upper()

    return CLASSIFICACAO_PARA_ESTADO.get(
        classificacao_normalizada,
        ESTADO_DESCOBERTA,
    )


def _extrair_item_watchlist(
    resultado_watchlist: dict[str, Any],
) -> dict[str, Any]:
    item = _objeto(
        resultado_watchlist.get(
            "item",
        )
    )

    if item:
        return deepcopy(
            item,
        )

    return {
        "key": resultado_watchlist.get(
            "key",
        ),
    }


def _extrair_chave(
    resultado: dict[str, Any],
    item: dict[str, Any],
) -> str:
    return _texto(
        resultado.get(
            "key",
            item.get(
                "key",
                "",
            ),
        ),
        "",
    )


def _extrair_metadata_lifecycle(
    item: dict[str, Any],
    *,
    origem: str,
    resultado_watchlist: (
        dict[str, Any] | None
    ) = None,
) -> dict[str, Any]:
    metadata_item = deepcopy(
        _objeto(
            item.get(
                "metadata",
            )
        )
    )

    metadata_lifecycle = {
        **metadata_item,
        "lifecycle_bridge_origin": origem,
        "watchlist_priority": item.get(
            "priority",
        ),
        "watchlist_classification": item.get(
            "classification",
        ),
        "watchlist_active": item.get(
            "active",
        ),
        "distancia_surebet": item.get(
            "distancia_surebet",
        ),
    }

    if resultado_watchlist is not None:
        metadata_lifecycle.update({
            "watchlist_action": (
                resultado_watchlist.get(
                    "action",
                )
            ),
            "watchlist_created": (
                resultado_watchlist.get(
                    "created",
                )
            ),
            "watchlist_updated": (
                resultado_watchlist.get(
                    "updated",
                )
            ),
            "watchlist_deactivated": (
                resultado_watchlist.get(
                    "deactivated",
                )
            ),
        })

    return metadata_lifecycle


class LifecycleBridge:
    """
    Camada de integração entre os módulos de
    inteligência e o Opportunity Lifecycle.

    O Bridge evita que Watchlist, Promotion,
    Dispatcher, Scheduler e outros módulos
    dependam diretamente dos detalhes internos
    do Lifecycle Engine.
    """

    version = LIFECYCLE_BRIDGE_VERSION

    def __init__(
        self,
        *,
        lifecycle_engine: (
            OpportunityLifecycleEngine | None
        ) = None,
        registrar_eventos_watchlist: bool = True,
        expirar_ao_desativar: bool = True,
    ) -> None:
        self.lifecycle_engine = (
            lifecycle_engine
            or obter_opportunity_lifecycle_engine()
        )

        self.registrar_eventos_watchlist = bool(
            registrar_eventos_watchlist
        )

        self.expirar_ao_desativar = bool(
            expirar_ao_desativar
        )

        self._lock = threading.RLock()

        self._total_watchlist_processed = 0
        self._total_created = 0
        self._total_updated = 0
        self._total_ignored = 0
        self._total_events_registered = 0
        self._total_promotions = 0
        self._total_alerts = 0
        self._total_executed = 0
        self._total_expired = 0
        self._total_discarded = 0
        self._errors = 0

    def _registrar_evento_seguro(
        self,
        chave: str,
        evento: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        resultado = (
            self.lifecycle_engine
            .registrar_evento(
                chave,
                evento,
                details=details or {},
            )
        )

        if resultado.get(
            "registered",
        ):
            self._total_events_registered += 1

        return resultado

    def _garantir_oportunidade(
        self,
        *,
        chave: str,
        item: dict[str, Any],
        origem: str,
        resultado_watchlist: (
            dict[str, Any] | None
        ) = None,
    ) -> dict[str, Any]:
        existente = (
            self.lifecycle_engine
            .obter_oportunidade(
                chave,
            )
        )

        if existente is not None:
            return {
                "status": STATUS_OK,
                "created": False,
                "existing": True,
                "key": chave,
                "item": existente,
            }

        classificacao = item.get(
            "classification",
            item.get(
                "estado",
                "DADOS_INSUFICIENTES",
            ),
        )

        estado = _classificacao_para_estado(
            classificacao,
        )

        dados_criacao = {
            "key": chave,
            "jogo_id": item.get(
                "jogo_id",
            ),
            "surebet_id": item.get(
                "surebet_id",
            ),
            "mandante": item.get(
                "mandante",
            ),
            "visitante": item.get(
                "visitante",
            ),
            "mercado": item.get(
                "mercado",
            ),
            "estado": estado,
            "near_score": _numero(
                item.get(
                    "near_score",
                )
            ),
            "soma_probabilidades": _numero(
                item.get(
                    "soma_probabilidades",
                )
            ),
            "lucro_teorico_percentual": (
                _numero(
                    item.get(
                        "lucro_teorico_percentual",
                    )
                )
            ),
            "metadata": (
                _extrair_metadata_lifecycle(
                    item,
                    origem=origem,
                    resultado_watchlist=(
                        resultado_watchlist
                    ),
                )
            ),
        }

        resultado_criacao = (
            self.lifecycle_engine
            .criar_oportunidade(
                dados_criacao,
            )
        )

        if resultado_criacao.get(
            "created",
        ):
            self._total_created += 1

        return resultado_criacao

    def _sincronizar_estado(
        self,
        *,
        chave: str,
        item: dict[str, Any],
        origem: str,
        resultado_watchlist: (
            dict[str, Any] | None
        ) = None,
    ) -> dict[str, Any]:
        classificacao = item.get(
            "classification",
            item.get(
                "estado",
                "DADOS_INSUFICIENTES",
            ),
        )

        novo_estado = _classificacao_para_estado(
            classificacao,
        )

        metadata = _extrair_metadata_lifecycle(
            item,
            origem=origem,
            resultado_watchlist=(
                resultado_watchlist
            ),
        )

        resultado_atualizacao = (
            self.lifecycle_engine
            .atualizar_estado(
                chave,
                novo_estado,
                near_score=_numero(
                    item.get(
                        "near_score",
                    )
                ),
                soma_probabilidades=_numero(
                    item.get(
                        "soma_probabilidades",
                    )
                ),
                lucro_teorico_percentual=(
                    _numero(
                        item.get(
                            "lucro_teorico_percentual",
                        )
                    )
                ),
                metadata=metadata,
                evento="WATCHLIST_SINCRONIZADA",
            )
        )

        if resultado_atualizacao.get(
            "updated",
        ):
            self._total_updated += 1

        return resultado_atualizacao

    def _registrar_eventos_watchlist(
        self,
        *,
        chave: str,
        eventos: list[Any],
        origem: str,
    ) -> list[dict[str, Any]]:
        resultados: list[dict[str, Any]] = []

        if not self.registrar_eventos_watchlist:
            return resultados

        for evento_bruto in eventos:
            evento = _objeto(
                evento_bruto,
            )

            nome_original = _texto(
                evento.get(
                    "event",
                ),
                "ITEM_ATUALIZADO",
            ).upper()

            nome_lifecycle = (
                WATCHLIST_EVENT_MAP.get(
                    nome_original,
                    f"WATCHLIST_{nome_original}",
                )
            )

            details = deepcopy(
                _objeto(
                    evento.get(
                        "details",
                    )
                )
            )

            details.update({
                "origin": origem,
                "watchlist_event": nome_original,
            })

            resultado = (
                self._registrar_evento_seguro(
                    chave,
                    nome_lifecycle,
                    details=details,
                )
            )

            resultados.append({
                "watchlist_event": nome_original,
                "lifecycle_event": nome_lifecycle,
                "registered": resultado.get(
                    "registered",
                    False,
                ),
                "status": resultado.get(
                    "status",
                ),
            })

        return resultados

    def processar_watchlist(
        self,
        resultado_watchlist: dict[str, Any],
        *,
        origem: str = ORIGEM_WATCHLIST,
    ) -> dict[str, Any]:
        """
        Sincroniza um resultado produzido pelo
        Watchlist Engine com o Lifecycle Engine.
        """

        if not isinstance(
            resultado_watchlist,
            dict,
        ):
            raise TypeError(
                "resultado_watchlist deve ser "
                "um dicionário."
            )

        with self._lock:
            self._total_watchlist_processed += 1

            origem_normalizada = (
                _normalizar_origem(
                    origem,
                )
            )

            status_watchlist = _texto(
                resultado_watchlist.get(
                    "status",
                ),
                STATUS_OK,
            ).upper()

            action = _texto(
                resultado_watchlist.get(
                    "action",
                ),
                "SEM_ACAO",
            ).upper()

            item = _extrair_item_watchlist(
                resultado_watchlist,
            )

            chave = _extrair_chave(
                resultado_watchlist,
                item,
            )

            if status_watchlist == STATUS_ERRO:
                self._total_ignored += 1

                return {
                    "bridge": "LIFECYCLE_BRIDGE",
                    "version": self.version,
                    "status": STATUS_IGNORADO,
                    "synced": False,
                    "created": False,
                    "updated": False,
                    "expired": False,
                    "key": chave or None,
                    "origin": origem_normalizada,
                    "reason": (
                        "O resultado da Watchlist "
                        "contém erro."
                    ),
                    "watchlist_status": (
                        status_watchlist
                    ),
                    "watchlist_action": action,
                }

            if action == "IGNORADO":
                self._total_ignored += 1

                return {
                    "bridge": "LIFECYCLE_BRIDGE",
                    "version": self.version,
                    "status": STATUS_IGNORADO,
                    "synced": False,
                    "created": False,
                    "updated": False,
                    "expired": False,
                    "key": chave or None,
                    "origin": origem_normalizada,
                    "reason": (
                        resultado_watchlist.get(
                            "reason",
                            "Item ignorado pela Watchlist.",
                        )
                    ),
                    "watchlist_status": (
                        status_watchlist
                    ),
                    "watchlist_action": action,
                }

            if not chave:
                self._errors += 1

                return {
                    "bridge": "LIFECYCLE_BRIDGE",
                    "version": self.version,
                    "status": STATUS_ERRO,
                    "synced": False,
                    "created": False,
                    "updated": False,
                    "expired": False,
                    "key": None,
                    "origin": origem_normalizada,
                    "error": (
                        "Não foi possível determinar "
                        "a chave da oportunidade."
                    ),
                }

            if not item:
                self._errors += 1

                return {
                    "bridge": "LIFECYCLE_BRIDGE",
                    "version": self.version,
                    "status": STATUS_ERRO,
                    "synced": False,
                    "created": False,
                    "updated": False,
                    "expired": False,
                    "key": chave,
                    "origin": origem_normalizada,
                    "error": (
                        "O resultado da Watchlist não "
                        "contém o item da oportunidade."
                    ),
                }

            resultado_criacao = (
                self._garantir_oportunidade(
                    chave=chave,
                    item=item,
                    origem=origem_normalizada,
                    resultado_watchlist=(
                        resultado_watchlist
                    ),
                )
            )

            resultado_atualizacao = (
                self._sincronizar_estado(
                    chave=chave,
                    item=item,
                    origem=origem_normalizada,
                    resultado_watchlist=(
                        resultado_watchlist
                    ),
                )
            )

            eventos_watchlist = _lista(
                resultado_watchlist.get(
                    "events",
                )
            )

            eventos_registrados = (
                self._registrar_eventos_watchlist(
                    chave=chave,
                    eventos=eventos_watchlist,
                    origem=origem_normalizada,
                )
            )

            expirado = False
            resultado_expiracao: (
                dict[str, Any] | None
            ) = None

            desativado = bool(
                resultado_watchlist.get(
                    "deactivated",
                    False,
                )
            )

            item_ativo = bool(
                item.get(
                    "active",
                    True,
                )
            )

            if (
                self.expirar_ao_desativar
                and (
                    desativado
                    or not item_ativo
                )
            ):
                resultado_expiracao = (
                    self.lifecycle_engine
                    .marcar_como_expirada(
                        chave,
                        reason=(
                            resultado_watchlist.get(
                                "reason",
                                (
                                    "A oportunidade deixou "
                                    "de ser monitorável."
                                ),
                            )
                        ),
                    )
                )

                expirado = bool(
                    resultado_expiracao.get(
                        "expired",
                    )
                )

                if expirado:
                    self._total_expired += 1

            oportunidade = (
                self.lifecycle_engine
                .obter_oportunidade(
                    chave,
                )
            )

            return {
                "bridge": "LIFECYCLE_BRIDGE",
                "version": self.version,
                "status": STATUS_OK,
                "synced": True,
                "created": bool(
                    resultado_criacao.get(
                        "created",
                    )
                ),
                "updated": bool(
                    resultado_atualizacao.get(
                        "updated",
                    )
                ),
                "expired": expirado,
                "key": chave,
                "origin": origem_normalizada,
                "watchlist_status": status_watchlist,
                "watchlist_action": action,
                "lifecycle_state": (
                    oportunidade.get(
                        "estado",
                    )
                    if oportunidade
                    else None
                ),
                "events_received": len(
                    eventos_watchlist,
                ),
                "events_registered": sum(
                    1
                    for resultado
                    in eventos_registrados
                    if resultado.get(
                        "registered",
                    )
                ),
                "event_results": (
                    eventos_registrados
                ),
                "creation_result": (
                    resultado_criacao
                ),
                "update_result": (
                    resultado_atualizacao
                ),
                "expiration_result": (
                    resultado_expiracao
                ),
                "item": oportunidade,
            }

    def processar_watchlist_seguro(
        self,
        resultado_watchlist: dict[str, Any],
        *,
        origem: str = ORIGEM_WATCHLIST,
    ) -> dict[str, Any]:
        """
        Executa a sincronização sem propagar
        exceções para o módulo chamador.
        """

        try:
            return self.processar_watchlist(
                resultado_watchlist,
                origem=origem,
            )

        except Exception as erro:
            with self._lock:
                self._errors += 1

            LOGGER.exception(
                "Erro durante a sincronização "
                "Watchlist → Lifecycle."
            )

            return {
                "bridge": "LIFECYCLE_BRIDGE",
                "version": self.version,
                "status": STATUS_ERRO,
                "synced": False,
                "created": False,
                "updated": False,
                "expired": False,
                "key": resultado_watchlist.get(
                    "key",
                )
                if isinstance(
                    resultado_watchlist,
                    dict,
                )
                else None,
                "origin": _normalizar_origem(
                    origem,
                ),
                "error": str(
                    erro,
                ),
            }

    def processar_lote_watchlist(
        self,
        resultados_watchlist: (
            dict[str, Any] | list[Any]
        ),
        *,
        origem: str = ORIGEM_WATCHLIST,
    ) -> dict[str, Any]:
        """
        Sincroniza um lote de resultados da
        Watchlist.
        """

        if isinstance(
            resultados_watchlist,
            dict,
        ):
            itens = _lista(
                resultados_watchlist.get(
                    "items",
                )
            )

        elif isinstance(
            resultados_watchlist,
            list,
        ):
            itens = resultados_watchlist

        else:
            raise TypeError(
                "resultados_watchlist deve ser "
                "um dicionário ou uma lista."
            )

        resultados: list[dict[str, Any]] = []

        total_sincronizados = 0
        total_criados = 0
        total_atualizados = 0
        total_expirados = 0
        total_ignorados = 0
        total_erros = 0

        for indice, item_bruto in enumerate(
            itens,
        ):
            item = _objeto(
                item_bruto,
            )

            resultado = (
                self.processar_watchlist_seguro(
                    item,
                    origem=origem,
                )
            )

            resultado[
                "batch_index"
            ] = indice

            resultados.append(
                resultado,
            )

            total_sincronizados += int(
                bool(
                    resultado.get(
                        "synced",
                    )
                )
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

            total_expirados += int(
                bool(
                    resultado.get(
                        "expired",
                    )
                )
            )

            total_ignorados += int(
                resultado.get(
                    "status",
                )
                == STATUS_IGNORADO
            )

            total_erros += int(
                resultado.get(
                    "status",
                )
                == STATUS_ERRO
            )

        return {
            "bridge": "LIFECYCLE_BRIDGE_BATCH",
            "version": self.version,
            "status": (
                STATUS_ERRO
                if (
                    resultados
                    and total_erros
                    == len(
                        resultados,
                    )
                )
                else STATUS_OK
            ),
            "origin": _normalizar_origem(
                origem,
            ),
            "total_received": len(
                itens,
            ),
            "total_processed": len(
                resultados,
            ),
            "total_synced": (
                total_sincronizados
            ),
            "total_created": total_criados,
            "total_updated": total_atualizados,
            "total_expired": total_expirados,
            "total_ignored": total_ignorados,
            "total_errors": total_erros,
            "items": resultados,
        }

    def registrar_promocao(
        self,
        chave: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Registra que uma oportunidade foi
        promovida automaticamente para Surebet.
        """

        with self._lock:
            oportunidade = (
                self.lifecycle_engine
                .obter_oportunidade(
                    chave,
                )
            )

            if oportunidade is None:
                return {
                    "bridge": "LIFECYCLE_BRIDGE",
                    "version": self.version,
                    "status": STATUS_NAO_ENCONTRADO,
                    "registered": False,
                    "key": chave,
                }

            resultado_estado = (
                self.lifecycle_engine
                .atualizar_estado(
                    chave,
                    ESTADO_SUREBET,
                    evento=(
                        EVENTO_PROMOCAO_AUTOMATICA
                    ),
                    metadata={
                        "lifecycle_bridge_origin": (
                            ORIGEM_AUTO_PROMOTION
                        ),
                        **deepcopy(
                            details or {},
                        ),
                    },
                )
            )

            resultado_evento = (
                self._registrar_evento_seguro(
                    chave,
                    EVENTO_PROMOCAO_AUTOMATICA,
                    details={
                        "origin": (
                            ORIGEM_AUTO_PROMOTION
                        ),
                        **deepcopy(
                            details or {},
                        ),
                    },
                )
            )

            self._total_promotions += 1

            return {
                "bridge": "LIFECYCLE_BRIDGE",
                "version": self.version,
                "status": STATUS_OK,
                "registered": True,
                "key": chave,
                "state_result": resultado_estado,
                "event_result": resultado_evento,
                "item": (
                    self.lifecycle_engine
                    .obter_oportunidade(
                        chave,
                    )
                ),
            }

    def registrar_alerta(
        self,
        chave: str,
        *,
        alerta_id: Any = None,
        status: str = "ENVIADO",
        canal: str = "dashboard",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Registra a evolução de um alerta ligado
        à oportunidade.
        """

        status_normalizado = _texto(
            status,
            "ENVIADO",
        ).upper()

        evento_por_status = {
            "GERADO": EVENTO_ALERTA_GERADO,
            "LIBERADO": EVENTO_ALERTA_LIBERADO,
            "BLOQUEADO": EVENTO_ALERTA_BLOQUEADO,
            "ENVIADO": EVENTO_ALERTA_ENVIADO,
            "DESPACHADO": EVENTO_ALERTA_DESPACHADO,
            "FALHOU": EVENTO_ALERTA_FALHOU,
            "ERRO": EVENTO_ALERTA_FALHOU,
        }

        evento = evento_por_status.get(
            status_normalizado,
            EVENTO_ALERTA_ENVIADO,
        )

        with self._lock:
            resultado = (
                self._registrar_evento_seguro(
                    chave,
                    evento,
                    details={
                        "origin": ORIGEM_DISPATCHER,
                        "alert_id": alerta_id,
                        "alert_status": (
                            status_normalizado
                        ),
                        "channel": _texto(
                            canal,
                            "dashboard",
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
                self._total_alerts += 1

            return {
                "bridge": "LIFECYCLE_BRIDGE",
                "version": self.version,
                "status": resultado.get(
                    "status",
                    STATUS_OK,
                ),
                "registered": resultado.get(
                    "registered",
                    False,
                ),
                "key": chave,
                "event": evento,
                "result": resultado,
            }

    def marcar_executada(
        self,
        chave: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Marca a oportunidade como executada.
        """

        with self._lock:
            resultado = (
                self.lifecycle_engine
                .marcar_como_executada(
                    chave,
                    details={
                        "origin": ORIGEM_MANUAL,
                        **deepcopy(
                            details or {},
                        ),
                    },
                )
            )

            if resultado.get(
                "executed",
            ):
                self._total_executed += 1

            return {
                "bridge": "LIFECYCLE_BRIDGE",
                "version": self.version,
                **resultado,
            }

    def marcar_expirada(
        self,
        chave: str,
        *,
        reason: str,
    ) -> dict[str, Any]:
        """
        Marca a oportunidade como expirada.
        """

        with self._lock:
            resultado = (
                self.lifecycle_engine
                .marcar_como_expirada(
                    chave,
                    reason=reason,
                )
            )

            if resultado.get(
                "expired",
            ):
                self._total_expired += 1

            return {
                "bridge": "LIFECYCLE_BRIDGE",
                "version": self.version,
                **resultado,
            }

    def marcar_descartada(
        self,
        chave: str,
        *,
        reason: str,
    ) -> dict[str, Any]:
        """
        Marca a oportunidade como descartada.
        """

        with self._lock:
            resultado = (
                self.lifecycle_engine
                .marcar_como_descartada(
                    chave,
                    reason=reason,
                )
            )

            if resultado.get(
                "discarded",
            ):
                self._total_discarded += 1

            return {
                "bridge": "LIFECYCLE_BRIDGE",
                "version": self.version,
                **resultado,
            }

    def obter_oportunidade(
        self,
        chave: str,
    ) -> dict[str, Any] | None:
        return (
            self.lifecycle_engine
            .obter_oportunidade(
                chave,
            )
        )

    def snapshot(
        self,
    ) -> dict[str, Any]:
        return (
            self.lifecycle_engine
            .snapshot()
        )

    def stats(
        self,
    ) -> dict[str, Any]:
        with self._lock:
            return {
                "version": self.version,
                "total_watchlist_processed": (
                    self._total_watchlist_processed
                ),
                "total_created": (
                    self._total_created
                ),
                "total_updated": (
                    self._total_updated
                ),
                "total_ignored": (
                    self._total_ignored
                ),
                "total_events_registered": (
                    self._total_events_registered
                ),
                "total_promotions": (
                    self._total_promotions
                ),
                "total_alerts": (
                    self._total_alerts
                ),
                "total_executed": (
                    self._total_executed
                ),
                "total_expired": (
                    self._total_expired
                ),
                "total_discarded": (
                    self._total_discarded
                ),
                "errors": self._errors,
                "registrar_eventos_watchlist": (
                    self.registrar_eventos_watchlist
                ),
                "expirar_ao_desativar": (
                    self.expirar_ao_desativar
                ),
                "lifecycle": (
                    self.lifecycle_engine.stats()
                ),
            }


_LIFECYCLE_BRIDGE = LifecycleBridge()


def obter_lifecycle_bridge(
) -> LifecycleBridge:
    return _LIFECYCLE_BRIDGE


def sincronizar_watchlist_lifecycle(
    resultado_watchlist: dict[str, Any],
    *,
    origem: str = ORIGEM_WATCHLIST,
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .processar_watchlist_seguro(
            resultado_watchlist,
            origem=origem,
        )
    )


def sincronizar_lote_watchlist_lifecycle(
    resultados_watchlist: (
        dict[str, Any] | list[Any]
    ),
    *,
    origem: str = ORIGEM_WATCHLIST,
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .processar_lote_watchlist(
            resultados_watchlist,
            origem=origem,
        )
    )


def registrar_promocao_lifecycle(
    chave: str,
    *,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .registrar_promocao(
            chave,
            details=details,
        )
    )


def registrar_alerta_lifecycle(
    chave: str,
    *,
    alerta_id: Any = None,
    status: str = "ENVIADO",
    canal: str = "dashboard",
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .registrar_alerta(
            chave,
            alerta_id=alerta_id,
            status=status,
            canal=canal,
            details=details,
        )
    )


def marcar_oportunidade_executada(
    chave: str,
    *,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .marcar_executada(
            chave,
            details=details,
        )
    )


def marcar_oportunidade_expirada(
    chave: str,
    *,
    reason: str,
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .marcar_expirada(
            chave,
            reason=reason,
        )
    )


def marcar_oportunidade_descartada(
    chave: str,
    *,
    reason: str,
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .marcar_descartada(
            chave,
            reason=reason,
        )
    )


def obter_status_lifecycle_bridge(
) -> dict[str, Any]:
    return (
        _LIFECYCLE_BRIDGE
        .stats()
    )