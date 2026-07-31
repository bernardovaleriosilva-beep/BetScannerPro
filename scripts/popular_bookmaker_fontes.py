from database.database import SessionLocal

from app.models.bookmaker import Bookmaker
from app.models.bookmaker_fonte import BookmakerFonte


FONTES = [
    {
        "bookmaker_api_nome": "betano",
        "api_nome": "betano_uk",
        "nome_exibicao": "Betano (UK)",
        "regiao": "uk",
        "ativa": True,
        "aceita_comparacao_br": False,
    },
]


def popular_bookmaker_fontes() -> None:
    banco = SessionLocal()

    try:
        for dados_fonte in FONTES:
            bookmaker = (
                banco.query(Bookmaker)
                .filter(
                    Bookmaker.api_nome
                    == dados_fonte["bookmaker_api_nome"]
                )
                .first()
            )

            if bookmaker is None:
                print(
                    "Bookmaker não encontrada: "
                    f"{dados_fonte['bookmaker_api_nome']}"
                )
                continue

            fonte_existente = (
                banco.query(BookmakerFonte)
                .filter(
                    BookmakerFonte.api_nome
                    == dados_fonte["api_nome"]
                )
                .first()
            )

            if fonte_existente is not None:
                print(
                    "Fonte já cadastrada: "
                    f"{dados_fonte['api_nome']}"
                )
                continue

            fonte = BookmakerFonte(
                bookmaker_id=bookmaker.id,
                api_nome=dados_fonte["api_nome"],
                nome_exibicao=dados_fonte["nome_exibicao"],
                regiao=dados_fonte["regiao"],
                ativa=dados_fonte["ativa"],
                aceita_comparacao_br=(
                    dados_fonte["aceita_comparacao_br"]
                ),
            )

            banco.add(fonte)

            print(
                "Fonte cadastrada: "
                f"{dados_fonte['api_nome']}"
            )

        banco.commit()
        print("Processo concluído.")

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()


if __name__ == "__main__":
    popular_bookmaker_fontes()