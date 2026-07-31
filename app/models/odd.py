from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from database.database import Base


class Odd(Base):
    __tablename__ = "odds"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    jogo_id = Column(
        Integer,
        ForeignKey("jogos.id"),
        nullable=False,
    )

    bookmaker_fonte_id = Column(
        Integer,
        ForeignKey("bookmaker_fontes.id"),
        nullable=True,
        index=True,
    )

    casa = Column(
        String,
        nullable=False,
    )

    mercado = Column(
        String,
        nullable=False,
    )

    resultado = Column(
        String,
        nullable=False,
    )

    odd = Column(
        Float,
        nullable=False,
    )

    ultima_atualizacao = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    alerta_disparado = Column(
        Boolean,
        default=False,
        nullable=False,
    )

    jogo = relationship(
        "Jogo",
        back_populates="odds",
    )

    bookmaker_fonte = relationship(
        "BookmakerFonte",
        back_populates="odds",
    )

    historico = relationship(
        "HistoricoOdd",
        back_populates="odd",
        cascade="all, delete-orphan",
    )

    alertas = relationship(
        "Alerta",
        back_populates="odd",
        cascade="all, delete-orphan",
    )