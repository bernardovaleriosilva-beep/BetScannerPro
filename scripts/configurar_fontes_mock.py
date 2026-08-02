from datetime import UTC, datetime

from app.models.bookmaker import Bookmaker
from app.models.bookmaker_fonte import BookmakerFonte
from app.services.bookmaker_fonte_admin_service import (
    aprovar_fonte,
    vincular_fonte_a_bookmaker,
)
from database.database import SessionLocal


BOOKMAKERS_MOCK = [
    {
        "fonte_api_nome": "mock_casa_a",
        "bookmaker_api_nome": "mock_bookmaker_a",
        "nome": "Casa Mock A (DEV)",
    },
    {
        "fonte_api_nome": "mock_casa_b",
        "bookmaker_api_nome": "mock_bookmaker_b",
        "nome": "Casa Mock B (DEV)",
    },
]


def obter_ou_criar_bookmaker(
    banco,
    *,
    api_nome: str,
    nome: str,
) -> Bookmaker:
    bookmaker = (
        banco.query(Bookmaker)
        .filter(Bookmaker.api_nome == api_nome)
        .first()
    )

    if bookmaker is not None:
        bookmaker.ativa = True
        bookmaker.regulada_br = True
        banco.commit()
        banco.refresh(bookmaker)

        return bookmaker

    bookmaker = Bookmaker(
        nome=nome,
        api_nome=api_nome,
        pais="BR",
        regulada_br=True,
        ativa=True,
        site=None,
        criado_em=datetime.now(UTC),
    )

    banco.add(bookmaker)
    banco.commit()
    banco.refresh(bookmaker)

    return bookmaker


def configurar_fontes_mock() -> None:
    banco = SessionLocal()

    try:
        for configuracao in BOOKMAKERS_MOCK:
            fonte = (
                banco.query(BookmakerFonte)
                .filter(
                    BookmakerFonte.api_nome
                    == configuracao["fonte_api_nome"]
                )
                .first()
            )

            if fonte is None:
                print(
                    "Fonte não encontrada: "
                    f"{configuracao['fonte_api_nome']}"
                )
                continue

            bookmaker = obter_ou_criar_bookmaker(
                banco,
                api_nome=configuracao[
                    "bookmaker_api_nome"
                ],
                nome=configuracao["nome"],
            )

            if fonte.bookmaker_id != bookmaker.id:
                fonte = vincular_fonte_a_bookmaker(
                    banco=banco,
                    fonte_id=fonte.id,
                    bookmaker_id=bookmaker.id,
                )

            if (
                not fonte.ativa
                or not fonte.aceita_comparacao_br
            ):
                fonte = aprovar_fonte(
                    banco=banco,
                    fonte_id=fonte.id,
                )

            print(
                "Fonte configurada: "
                f"{fonte.api_nome} -> "
                f"{bookmaker.nome}"
            )

        print("Configuração mock concluída.")

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()


if __name__ == "__main__":
    configurar_fontes_mock()