from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.database import Base


class Surebet(Base):
    __tablename__ = "surebets"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    jogo_id: Mapped[int] = mapped_column(
        ForeignKey(
            "jogos.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    mercado: Mapped[str] = mapped_column(
        String,
        nullable=False,
        index=True,
    )

    soma_probabilidades: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    lucro_percentual: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    investimento_total: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    retorno_garantido: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    snapshot: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    ativa: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
    )

    criada_em: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    atualizada_em: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    jogo = relationship(
        "Jogo",
        back_populates="surebets",
    )