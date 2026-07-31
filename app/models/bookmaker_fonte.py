from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.database import Base


class BookmakerFonte(Base):
    __tablename__ = "bookmaker_fontes"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    bookmaker_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "bookmakers.id",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    api_nome: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False,
        index=True,
    )

    nome_exibicao: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    regiao: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    ativa: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    aceita_comparacao_br: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    criado_em: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    bookmaker = relationship(
        "Bookmaker",
        back_populates="fontes",
    )

    odds = relationship(
    "Odd",
    back_populates="bookmaker_fonte",
    )
    
    def __repr__(self) -> str:
        return (
            f"<BookmakerFonte("
            f"id={self.id}, "
            f"api_nome='{self.api_nome}', "
            f"ativa={self.ativa}, "
            f"aceita_comparacao_br={self.aceita_comparacao_br}"
            f")>"
        )