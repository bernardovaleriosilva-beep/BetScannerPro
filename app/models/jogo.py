from sqlalchemy import Boolean, Column, Integer, String
from sqlalchemy.orm import relationship

from database.database import Base


class Jogo(Base):
    __tablename__ = "jogos"

    id = Column(Integer, primary_key=True, index=True)
    evento_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )
    surebets = relationship(
    "Surebet",
    back_populates="jogo",
    cascade="all, delete-orphan",
    )

    esporte = Column(String, nullable=False)
    mandante = Column(String, nullable=False)
    visitante = Column(String, nullable=False)
    inicio = Column(String, nullable=False)
    status = Column(String, nullable=False, default="agendado")
    ativo = Column(Boolean, nullable=False, default=True)

    odds = relationship(
        "Odd",
        back_populates="jogo",
        cascade="all, delete-orphan",
    )