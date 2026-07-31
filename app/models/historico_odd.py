from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship

from database.database import Base


class HistoricoOdd(Base):
    __tablename__ = "historico_odds"

    id = Column(Integer, primary_key=True, index=True)

    odd_id = Column(
        Integer,
        ForeignKey("odds.id"),
        nullable=False,
    )

    valor = Column(Float, nullable=False)

    data_hora = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    odd = relationship(
        "Odd",
        back_populates="historico",
    )