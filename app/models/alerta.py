from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from database.database import Base


class Alerta(Base):
    __tablename__ = "alertas"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    odd_id = Column(
        Integer,
        ForeignKey("odds.id"),
        nullable=False,
    )

    variacao = Column(
        Float,
        nullable=False,
    )

    mensagem = Column(
        String,
        nullable=False,
    )

    criado_em = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    odd = relationship(
        "Odd",
        back_populates="alertas",
    )