from __future__ import annotations

import logging
import threading
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


LOGGER = logging.getLogger(__name__)

OPPORTUNITY_LIFECYCLE_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_CRIADO = "CRIADO"
STATUS_ATUALIZADO = "ATUALIZADO"
STATUS_NAO_ENCONTRADO = "NAO_ENCONTRADO"
STATUS_ERRO = "ERRO"

ESTADO_DESCOBERTA = "DESCOBERTA"
ESTADO_OBSERVAR = "OBSERVAR"
ESTADO_MUITO_PROXIMA = "MUITO_PROXIMA"
ESTADO_QUASE_PRONTA = "QUASE_PRONTA"
ESTADO_SUREBET = "SUREBET"
ESTADO_EXECUTADA = "EXECUTADA"
ESTADO_EXPIRADA = "EXPIRADA"
ESTADO_DESCARTADA = "DESCARTADA"

EVENTO_CRIADA = "CRIADA"
EVENTO_ESTADO_ATUALIZADO = "ESTADO_ATUALIZADO"
EVENTO_NEAR_SCORE_SUBIU = "NEAR_SCORE_SUBIU"
EVENTO_NEAR_SCORE_CAIU = "NEAR_SCORE_CAIU"
EVENTO_CLASSIFICACAO_MELHOROU = "CLASSIFICACAO_MELHOROU"
EVENTO_CLASSIFICACAO_PIOROU = "CLASSIFICACAO_PIOROU"
EVENTO_VIROU_SUREBET = "VIROU_SUREBET"
EVENTO_ALERTA_ENVIADO = "ALERTA_ENVIADO"
EVENTO_EXECUTADA = "EXECUTADA"
EVENTO_EXPIRADA = "EXPIRADA"
EVENTO_DESCARTADA = "DESCARTADA"
EVENTO_METADATA_ATUALIZADA = "METADATA_ATUALIZADA"

ESTADOS_VALIDOS: tuple[str, ...] = (
    ESTADO_DESCOBERTA,
    ESTADO_OBSERVAR,
    ESTADO_MUITO_PROXIMA,
    ESTADO_QUASE_PRONTA,
    ESTADO_SUREBET,
    ESTADO_EXECUTADA,
    ESTADO_EXPIRADA,
    ESTADO_DESCARTADA,
)

ORDEM_ESTADOS: dict[str, int] = {
    ESTADO_DESCOBERTA: 0,
    ESTADO_OBSERVAR: 1,
    ESTADO_MUITO_PROXIMA: 2,
    ESTADO_QUASE_PRONTA: 3,
    ESTADO_SUREBET: 4,
    ESTADO_EXECUTADA: 5,
    ESTADO_EXPIRADA: -1,
    ESTADO_DESCARTADA: -2,
}

ESTADOS_FINAIS: set[str] = {
    ESTADO_EXECUTADA,
    ESTADO_EXPIRADA,
    ESTADO_DESCARTADA,
}


def _agora() -> datetime:
    return datetime.now(
        timezone.utc,
    )


def _agora_iso() -> str:
    return _agora().isoformat()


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


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    if isinstance(
        valor,
        dict,
    ):
        return valor

    return {}


def _normalizar_estado(
    estado: Any,
    padrao: str = ESTADO_DESCOBERTA,
) -> str:
    estado_normalizado = _normalizar_texto(
        estado,
        padrao,
    ).upper()

    if estado_normalizado in ESTADOS_VALIDOS:
        return estado_normalizado

    return padrao


def criar_chave_lifecycle(
    *,
    jogo_id: Any,
    mercado: Any,
) -> str:
    """
    Cria uma chave única por jogo e mercado.
    """

    return (
        f"jogo:{jogo_id}:"
        f"mercado:{_normalizar_texto(mercado).upper()}"
    )


@dataclass(slots=True)
class LifecycleEvent:
    """
    Evento registrado durante a vida da oportunidade.
    """

    event: str
    created_at: datetime = field(
        default_factory=_agora,
    )
    from_state: str | None = None
    to_state: str | None = None
    details: dict[str, Any] = field(
        default_factory=dict,
    )

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return {
            "event": self.event,
            "created_at": self.created_at.isoformat(),
            "from_state": self.from_state,
            "to_state": self.to_state,
            "details": deepcopy(
                self.details,
            ),
        }


@dataclass(slots=True)
class OpportunityLifecycle:
    """
    Representa o ciclo de vida de uma oportunidade.
    """

    key: str
    jogo_id: Any = None
    surebet_id: Any = None

    mandante: str = "SEM_DADOS"
    visitante: str = "SEM_DADOS"
    mercado: str = "SEM_DADOS"

    estado: str = ESTADO_DESCOBERTA
    estado_anterior: str | None = None

    near_score: float = 0.0
    soma_probabilidades: float = 0.0
    lucro_teorico_percentual: float = 0.0

    active: bool = True
    executed: bool = False
    expired: bool = False
    discarded: bool = False

    created_at: datetime = field(
        default_factory=_agora,
    )
    updated_at: datetime = field(
        default_factory=_agora,
    )
    converted_at: datetime | None = None
    executed_at: datetime | None = None
    expired_at: datetime | None = None
    discarded_at: datetime | None = None

    update_count: int = 0

    events: list[LifecycleEvent] = field(
        default_factory=list,
    )
    metadata: dict[str, Any] = field(
        default_factory=dict,
    )

    def touch(
        self,
    ) -> None:
        self.updated_at = _agora()
        self.update_count += 1

    def add_event(
        self,
        event: str,
        *,
        from_state: str | None = None,
        to_state: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.events.append(
            LifecycleEvent(
                event=_normalizar_texto(
                    event,
                    "EVENTO",
                ).upper(),
                from_state=from_state,
                to_state=to_state,
                details=details or {},
            )
        )

    def tempo_total_segundos(
        self,
    ) -> float:
        fim = (
            self.executed_at
            or self.expired_at
            or self.discarded_at
            or _agora()
        )

        return round(
            max(
                0.0,
                (
                    fim
                    - self.created_at
                ).total_seconds(),
            ),
            4,
        )

    def tempo_ate_surebet_segundos(
        self,
    ) -> float | None:
        if self.converted_at is None:
            return None

        return round(
            max(
                0.0,
                (
                    self.converted_at
                    - self.created_at
                ).total_seconds(),
            ),
            4,
        )

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return {
            "key": self.key,
            "jogo_id": self.jogo_id,
            "surebet_id": self.surebet_id,
            "mandante": self.mandante,
            "visitante": self.visitante,
            "mercado": self.mercado,
            "estado": self.estado,
            "estado_anterior": self.estado_anterior,
            "near_score": self.near_score,
            "soma_probabilidades": (
                self.soma_probabilidades
            ),
            "lucro_teorico_percentual": (
                self.lucro_teorico_percentual
            ),
            "active": self.active,
            "executed": self.executed,
            "expired": self.expired,
            "discarded": self.discarded,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "converted_at": (
                self.converted_at.isoformat()
                if self.converted_at
                else None
            ),
            "executed_at": (
                self.executed_at.isoformat()
                if self.executed_at
                else None
            ),
            "expired_at": (
                self.expired_at.isoformat()
                if self.expired_at
                else None
            ),
            "discarded_at": (
                self.discarded_at.isoformat()
                if self.discarded_at
                else None
            ),
            "tempo_total_segundos": (
                self.tempo_total_segundos()
            ),
            "tempo_ate_surebet_segundos": (
                self.tempo_ate_surebet_segundos()
            ),
            "update_count": self.update_count,
            "events": [
                evento.to_dict()
                for evento in self.events
            ],
            "metadata": deepcopy(
                self.metadata,
            ),
        }


class OpportunityLifecycleEngine:
    """
    Armazena e gerencia o ciclo de vida completo
    das oportunidades.
    """

    version = OPPORTUNITY_LIFECYCLE_VERSION

    def __init__(
        self,
        *,
        max_items: int = 10000,
        max_events_per_item: int = 500,
    ) -> None:
        self.max_items = max(
            1,
            _normalizar_inteiro(
                max_items,
                10000,
            ),
        )

        self.max_events_per_item = max(
            1,
            _normalizar_inteiro(
                max_events_per_item,
                500,
            ),
        )

        self._lock = threading.RLock()

        self._items: dict[
            str,
            OpportunityLifecycle,
        ] = {}

        self._total_created = 0
        self._total_events = 0
        self._total_state_changes = 0
        self._total_converted = 0
        self._total_executed = 0
        self._total_expired = 0
        self._total_discarded = 0
        self._total_removed = 0
        self._errors = 0

    def _limitar_eventos(
        self,
        item: OpportunityLifecycle,
    ) -> None:
        excesso = (
            len(
                item.events,
            )
            - self.max_events_per_item
        )

        if excesso > 0:
            del item.events[
                :excesso
            ]

    def _limitar_itens(
        self,
    ) -> None:
        if len(
            self._items,
        ) <= self.max_items:
            return

        itens_ordenados = sorted(
            self._items.values(),
            key=lambda item: item.updated_at,
        )

        excesso = (
            len(
                self._items,
            )
            - self.max_items
        )

        for item in itens_ordenados[
            :excesso
        ]:
            self._items.pop(
                item.key,
                None,
            )
            self._total_removed += 1

    def criar_oportunidade(
        self,
        dados: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Cria uma nova oportunidade ou retorna a
        existente pela mesma chave.
        """

        if not isinstance(
            dados,
            dict,
        ):
            raise TypeError(
                "dados deve ser um dicionário."
            )

        jogo_id = dados.get(
            "jogo_id",
        )

        mercado = _normalizar_texto(
            dados.get(
                "mercado",
            )
        )

        chave = _normalizar_texto(
            dados.get(
                "key",
            ),
            "",
        )

        if not chave:
            chave = criar_chave_lifecycle(
                jogo_id=jogo_id,
                mercado=mercado,
            )

        with self._lock:
            existente = self._items.get(
                chave,
            )

            if existente is not None:
                return {
                    "status": STATUS_OK,
                    "created": False,
                    "existing": True,
                    "key": chave,
                    "item": deepcopy(
                        existente.to_dict(),
                    ),
                }

            estado = _normalizar_estado(
                dados.get(
                    "estado",
                    dados.get(
                        "classification",
                        ESTADO_DESCOBERTA,
                    ),
                )
            )

            item = OpportunityLifecycle(
                key=chave,
                jogo_id=jogo_id,
                surebet_id=dados.get(
                    "surebet_id",
                ),
                mandante=_normalizar_texto(
                    dados.get(
                        "mandante",
                    )
                ),
                visitante=_normalizar_texto(
                    dados.get(
                        "visitante",
                    )
                ),
                mercado=mercado,
                estado=estado,
                near_score=_normalizar_numero(
                    dados.get(
                        "near_score",
                    )
                ),
                soma_probabilidades=(
                    _normalizar_numero(
                        dados.get(
                            "soma_probabilidades",
                        )
                    )
                ),
                lucro_teorico_percentual=(
                    _normalizar_numero(
                        dados.get(
                            "lucro_teorico_percentual",
                        )
                    )
                ),
                metadata=deepcopy(
                    _normalizar_objeto(
                        dados.get(
                            "metadata",
                        )
                    )
                ),
            )

            item.add_event(
                EVENTO_CRIADA,
                to_state=estado,
                details={
                    "near_score": item.near_score,
                    "soma_probabilidades": (
                        item.soma_probabilidades
                    ),
                    "lucro_teorico_percentual": (
                        item.lucro_teorico_percentual
                    ),
                },
            )

            if estado == ESTADO_SUREBET:
                item.converted_at = _agora()
                self._total_converted += 1

            self._items[
                chave
            ] = item

            self._total_created += 1
            self._total_events += 1

            self._limitar_itens()

            return {
                "status": STATUS_CRIADO,
                "created": True,
                "existing": False,
                "key": chave,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def registrar_evento(
        self,
        chave: str,
        evento: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Registra um evento sem alterar o estado.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "registered": False,
                    "key": chave,
                }

            item.touch()

            item.add_event(
                evento,
                from_state=item.estado,
                to_state=item.estado,
                details=details or {},
            )

            self._limitar_eventos(
                item,
            )

            self._total_events += 1

            return {
                "status": STATUS_OK,
                "registered": True,
                "key": chave,
                "event": (
                    item.events[
                        -1
                    ].to_dict()
                ),
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def atualizar_estado(
        self,
        chave: str,
        novo_estado: str,
        *,
        near_score: float | None = None,
        soma_probabilidades: float | None = None,
        lucro_teorico_percentual: float | None = None,
        metadata: dict[str, Any] | None = None,
        evento: str | None = None,
    ) -> dict[str, Any]:
        """
        Atualiza o estado e registra a transição.
        """

        estado_normalizado = _normalizar_estado(
            novo_estado,
        )

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "updated": False,
                    "key": chave,
                }

            estado_anterior = item.estado
            score_anterior = item.near_score

            if near_score is not None:
                item.near_score = _normalizar_numero(
                    near_score,
                    item.near_score,
                )

            if soma_probabilidades is not None:
                item.soma_probabilidades = (
                    _normalizar_numero(
                        soma_probabilidades,
                        item.soma_probabilidades,
                    )
                )

            if lucro_teorico_percentual is not None:
                item.lucro_teorico_percentual = (
                    _normalizar_numero(
                        lucro_teorico_percentual,
                        item.lucro_teorico_percentual,
                    )
                )

            if metadata:
                item.metadata.update(
                    metadata,
                )

            eventos_adicionais: list[str] = []

            if item.near_score > score_anterior:
                eventos_adicionais.append(
                    EVENTO_NEAR_SCORE_SUBIU
                )

            elif item.near_score < score_anterior:
                eventos_adicionais.append(
                    EVENTO_NEAR_SCORE_CAIU
                )

            if estado_normalizado != estado_anterior:
                ordem_anterior = ORDEM_ESTADOS.get(
                    estado_anterior,
                    0,
                )

                ordem_atual = ORDEM_ESTADOS.get(
                    estado_normalizado,
                    0,
                )

                if ordem_atual > ordem_anterior:
                    eventos_adicionais.append(
                        EVENTO_CLASSIFICACAO_MELHOROU
                    )

                elif ordem_atual < ordem_anterior:
                    eventos_adicionais.append(
                        EVENTO_CLASSIFICACAO_PIOROU
                    )

                if (
                    estado_anterior != ESTADO_SUREBET
                    and estado_normalizado == ESTADO_SUREBET
                ):
                    eventos_adicionais.append(
                        EVENTO_VIROU_SUREBET
                    )

                    if item.converted_at is None:
                        item.converted_at = _agora()
                        self._total_converted += 1

                item.estado_anterior = estado_anterior
                item.estado = estado_normalizado

                self._total_state_changes += 1

            item.touch()

            evento_principal = (
                _normalizar_texto(
                    evento,
                    EVENTO_ESTADO_ATUALIZADO,
                ).upper()
            )

            item.add_event(
                evento_principal,
                from_state=estado_anterior,
                to_state=estado_normalizado,
                details={
                    "previous_near_score": score_anterior,
                    "current_near_score": item.near_score,
                    "soma_probabilidades": (
                        item.soma_probabilidades
                    ),
                    "lucro_teorico_percentual": (
                        item.lucro_teorico_percentual
                    ),
                },
            )

            self._total_events += 1

            for evento_adicional in eventos_adicionais:
                item.add_event(
                    evento_adicional,
                    from_state=estado_anterior,
                    to_state=estado_normalizado,
                    details={
                        "previous_near_score": (
                            score_anterior
                        ),
                        "current_near_score": (
                            item.near_score
                        ),
                    },
                )

                self._total_events += 1

            self._limitar_eventos(
                item,
            )

            return {
                "status": STATUS_ATUALIZADO,
                "updated": True,
                "key": chave,
                "state_changed": (
                    estado_anterior
                    != estado_normalizado
                ),
                "previous_state": estado_anterior,
                "current_state": estado_normalizado,
                "events_added": [
                    evento_principal,
                    *eventos_adicionais,
                ],
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def marcar_como_executada(
        self,
        chave: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Marca a oportunidade como executada.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "executed": False,
                    "key": chave,
                }

            if item.executed:
                return {
                    "status": STATUS_OK,
                    "executed": False,
                    "already_executed": True,
                    "key": chave,
                    "item": deepcopy(
                        item.to_dict(),
                    ),
                }

            estado_anterior = item.estado

            item.estado_anterior = estado_anterior
            item.estado = ESTADO_EXECUTADA
            item.executed = True
            item.active = False
            item.executed_at = _agora()
            item.touch()

            item.add_event(
                EVENTO_EXECUTADA,
                from_state=estado_anterior,
                to_state=ESTADO_EXECUTADA,
                details=details or {},
            )

            self._total_events += 1
            self._total_state_changes += 1
            self._total_executed += 1

            self._limitar_eventos(
                item,
            )

            return {
                "status": STATUS_OK,
                "executed": True,
                "key": chave,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def marcar_como_expirada(
        self,
        chave: str,
        *,
        reason: str,
    ) -> dict[str, Any]:
        """
        Marca a oportunidade como expirada.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "expired": False,
                    "key": chave,
                }

            if item.expired:
                return {
                    "status": STATUS_OK,
                    "expired": False,
                    "already_expired": True,
                    "key": chave,
                    "item": deepcopy(
                        item.to_dict(),
                    ),
                }

            estado_anterior = item.estado

            item.estado_anterior = estado_anterior
            item.estado = ESTADO_EXPIRADA
            item.expired = True
            item.active = False
            item.expired_at = _agora()
            item.touch()

            item.add_event(
                EVENTO_EXPIRADA,
                from_state=estado_anterior,
                to_state=ESTADO_EXPIRADA,
                details={
                    "reason": reason,
                },
            )

            self._total_events += 1
            self._total_state_changes += 1
            self._total_expired += 1

            self._limitar_eventos(
                item,
            )

            return {
                "status": STATUS_OK,
                "expired": True,
                "key": chave,
                "reason": reason,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def marcar_como_descartada(
        self,
        chave: str,
        *,
        reason: str,
    ) -> dict[str, Any]:
        """
        Marca a oportunidade como descartada.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "discarded": False,
                    "key": chave,
                }

            if item.discarded:
                return {
                    "status": STATUS_OK,
                    "discarded": False,
                    "already_discarded": True,
                    "key": chave,
                    "item": deepcopy(
                        item.to_dict(),
                    ),
                }

            estado_anterior = item.estado

            item.estado_anterior = estado_anterior
            item.estado = ESTADO_DESCARTADA
            item.discarded = True
            item.active = False
            item.discarded_at = _agora()
            item.touch()

            item.add_event(
                EVENTO_DESCARTADA,
                from_state=estado_anterior,
                to_state=ESTADO_DESCARTADA,
                details={
                    "reason": reason,
                },
            )

            self._total_events += 1
            self._total_state_changes += 1
            self._total_discarded += 1

            self._limitar_eventos(
                item,
            )

            return {
                "status": STATUS_OK,
                "discarded": True,
                "key": chave,
                "reason": reason,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def obter_oportunidade(
        self,
        chave: str,
    ) -> dict[str, Any] | None:
        """
        Obtém uma oportunidade pela chave.
        """

        with self._lock:
            item = self._items.get(
                chave,
            )

            if item is None:
                return None

            return deepcopy(
                item.to_dict(),
            )

    def listar(
        self,
        *,
        estado: str | None = None,
        apenas_ativas: bool | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Lista oportunidades com filtros opcionais.
        """

        with self._lock:
            itens = list(
                self._items.values()
            )

            if estado is not None:
                estado_normalizado = _normalizar_estado(
                    estado,
                )

                itens = [
                    item
                    for item in itens
                    if item.estado == estado_normalizado
                ]

            if apenas_ativas is not None:
                itens = [
                    item
                    for item in itens
                    if item.active
                    is apenas_ativas
                ]

            itens.sort(
                key=lambda item: item.updated_at,
                reverse=True,
            )

            if limit is not None:
                itens = itens[
                    :max(
                        0,
                        _normalizar_inteiro(
                            limit,
                        ),
                    )
                ]

            return [
                deepcopy(
                    item.to_dict(),
                )
                for item in itens
            ]

    def remover(
        self,
        chave: str,
    ) -> dict[str, Any]:
        """
        Remove definitivamente uma oportunidade.
        """

        with self._lock:
            item = self._items.pop(
                chave,
                None,
            )

            if item is None:
                return {
                    "status": STATUS_NAO_ENCONTRADO,
                    "removed": False,
                    "key": chave,
                }

            self._total_removed += 1

            return {
                "status": STATUS_OK,
                "removed": True,
                "key": chave,
                "item": deepcopy(
                    item.to_dict(),
                ),
            }

    def snapshot(
        self,
    ) -> dict[str, Any]:
        """
        Retorna o estado completo do Lifecycle.
        """

        with self._lock:
            itens = list(
                self._items.values()
            )

            distribuicao_estados: dict[
                str,
                int,
            ] = {
                estado: 0
                for estado in ESTADOS_VALIDOS
            }

            for item in itens:
                distribuicao_estados[
                    item.estado
                ] = (
                    distribuicao_estados.get(
                        item.estado,
                        0,
                    )
                    + 1
                )

            return {
                "engine": (
                    "OPPORTUNITY_LIFECYCLE_ENGINE"
                ),
                "version": self.version,
                "generated_at": _agora_iso(),
                "total_items": len(
                    itens,
                ),
                "active_items": sum(
                    1
                    for item in itens
                    if item.active
                ),
                "finalized_items": sum(
                    1
                    for item in itens
                    if item.estado in ESTADOS_FINAIS
                ),
                "state_distribution": (
                    distribuicao_estados
                ),
                "items": [
                    deepcopy(
                        item.to_dict(),
                    )
                    for item in itens
                ],
            }

    def stats(
        self,
    ) -> dict[str, Any]:
        """
        Retorna estatísticas acumuladas.
        """

        with self._lock:
            itens = list(
                self._items.values()
            )

            tempos_conversao = [
                item.tempo_ate_surebet_segundos()
                for item in itens
                if item.tempo_ate_surebet_segundos()
                is not None
            ]

            media_conversao = (
                round(
                    sum(
                        tempos_conversao
                    )
                    / len(
                        tempos_conversao
                    ),
                    4,
                )
                if tempos_conversao
                else 0.0
            )

            return {
                "version": self.version,
                "items": len(
                    itens,
                ),
                "active_items": sum(
                    1
                    for item in itens
                    if item.active
                ),
                "total_created": (
                    self._total_created
                ),
                "total_events": (
                    self._total_events
                ),
                "total_state_changes": (
                    self._total_state_changes
                ),
                "total_converted_to_surebet": (
                    self._total_converted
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
                "total_removed": (
                    self._total_removed
                ),
                "average_conversion_seconds": (
                    media_conversao
                ),
                "errors": self._errors,
                "max_items": self.max_items,
                "max_events_per_item": (
                    self.max_events_per_item
                ),
            }

    def limpar(
        self,
    ) -> dict[str, Any]:
        """
        Remove todas as oportunidades.
        """

        with self._lock:
            quantidade = len(
                self._items,
            )

            self._items.clear()
            self._total_removed += quantidade

            return {
                "status": STATUS_OK,
                "removed": quantidade,
                "remaining": 0,
            }


_OPPORTUNITY_LIFECYCLE = (
    OpportunityLifecycleEngine()
)


def obter_opportunity_lifecycle_engine(
) -> OpportunityLifecycleEngine:
    return _OPPORTUNITY_LIFECYCLE


def criar_oportunidade(
    dados: dict[str, Any],
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .criar_oportunidade(
            dados,
        )
    )


def registrar_evento(
    chave: str,
    evento: str,
    *,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .registrar_evento(
            chave,
            evento,
            details=details,
        )
    )


def atualizar_estado(
    chave: str,
    novo_estado: str,
    **kwargs: Any,
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .atualizar_estado(
            chave,
            novo_estado,
            **kwargs,
        )
    )


def marcar_como_executada(
    chave: str,
    *,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .marcar_como_executada(
            chave,
            details=details,
        )
    )


def marcar_como_expirada(
    chave: str,
    *,
    reason: str,
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .marcar_como_expirada(
            chave,
            reason=reason,
        )
    )


def obter_oportunidade(
    chave: str,
) -> dict[str, Any] | None:
    return (
        _OPPORTUNITY_LIFECYCLE
        .obter_oportunidade(
            chave,
        )
    )


def obter_snapshot_lifecycle(
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .snapshot()
    )


def obter_status_lifecycle(
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .stats()
    )


def limpar_lifecycle(
) -> dict[str, Any]:
    return (
        _OPPORTUNITY_LIFECYCLE
        .limpar()
    )