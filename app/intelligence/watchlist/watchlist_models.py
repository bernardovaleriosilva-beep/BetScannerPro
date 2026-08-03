from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

WATCHLIST_MODELS_VERSION = "1.0.0"


def utc_now() -> datetime:
    """
    Retorna o horário UTC atual.
    """
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class WatchlistHistoryEvent:
    """
    Evento registrado durante a vida de uma Near Surebet.
    """

    event: str
    created_at: datetime = field(default_factory=utc_now)
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event": self.event,
            "created_at": self.created_at.isoformat(),
            "details": dict(self.details),
        }


@dataclass(slots=True)
class WatchlistItem:
    """
    Item monitorado pelo Watchlist Engine.
    """

    key: str

    jogo_id: Any = None
    surebet_id: Any = None

    mandante: str = "SEM_DADOS"
    visitante: str = "SEM_DADOS"

    mercado: str = "SEM_DADOS"

    classification: str = "SEM_DADOS"
    priority: str = "SEM_DADOS"

    near_score: float = 0.0

    soma_probabilidades: float = 0.0
    lucro_teorico_percentual: float = 0.0
    distancia_surebet: float = 0.0

    active: bool = True

    update_count: int = 0

    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    history: list[WatchlistHistoryEvent] = field(default_factory=list)

    metadata: dict[str, Any] = field(default_factory=dict)

    def touch(self) -> None:
        """
        Atualiza timestamp e contador.
        """
        self.updated_at = utc_now()
        self.update_count += 1

    def add_event(
        self,
        event: str,
        **details: Any,
    ) -> None:
        """
        Adiciona evento ao histórico.
        """
        self.history.append(
            WatchlistHistoryEvent(
                event=event,
                details=details,
            )
        )

    def deactivate(
        self,
        reason: str,
    ) -> None:
        """
        Marca item como inativo.
        """
        self.active = False
        self.touch()
        self.add_event(
            "DEACTIVATED",
            reason=reason,
        )

    def activate(self) -> None:
        """
        Reativa item.
        """
        self.active = True
        self.touch()
        self.add_event("ACTIVATED")

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,

            "jogo_id": self.jogo_id,
            "surebet_id": self.surebet_id,

            "mandante": self.mandante,
            "visitante": self.visitante,

            "mercado": self.mercado,

            "classification": self.classification,
            "priority": self.priority,

            "near_score": self.near_score,

            "soma_probabilidades": self.soma_probabilidades,
            "lucro_teorico_percentual": self.lucro_teorico_percentual,
            "distancia_surebet": self.distancia_surebet,

            "active": self.active,

            "update_count": self.update_count,

            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),

            "history": [
                evento.to_dict()
                for evento in self.history
            ],

            "metadata": dict(self.metadata),
        }


@dataclass(slots=True)
class WatchlistSnapshot:
    """
    Estado completo da Watchlist.
    """

    version: str = WATCHLIST_MODELS_VERSION

    total_items: int = 0
    active_items: int = 0
    inactive_items: int = 0

    items: list[WatchlistItem] = field(default_factory=list)

    generated_at: datetime = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "generated_at": self.generated_at.isoformat(),
            "total_items": self.total_items,
            "active_items": self.active_items,
            "inactive_items": self.inactive_items,
            "items": [
                item.to_dict()
                for item in self.items
            ],
        }