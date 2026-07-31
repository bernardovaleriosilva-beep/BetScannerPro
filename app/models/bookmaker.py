from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from database.database import Base


class Bookmaker(Base):
    __tablename__ = "bookmakers"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    nome = Column(
        String,
        nullable=False,
    )

    api_nome = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    pais = Column(
        String,
        nullable=True,
    )

    regulada_br = Column(
        Boolean,
        default=False,
        nullable=False,
    )

    ativa = Column(
        Boolean,
        default=True,
        nullable=False,
    )

    site = Column(
        String,
        nullable=True,
    )

    criado_em = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    fontes = relationship(
        "BookmakerFonte",
        back_populates="bookmaker",
        cascade="all, delete-orphan",
    )