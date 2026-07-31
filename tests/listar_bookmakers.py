from database.database import SessionLocal

from app.models.bookmaker import Bookmaker


def executar_teste() -> None:
    banco = SessionLocal()

    try:
        bookmakers = (
            banco.query(Bookmaker)
            .order_by(Bookmaker.nome.asc())
            .all()
        )

        print(
            f"\nBookmakers encontradas: {len(bookmakers)}\n"
        )

        for bookmaker in bookmakers:
            print(
                f"ID: {bookmaker.id} | "
                f"Nome: {bookmaker.nome} | "
                f"API: {bookmaker.api_nome} | "
                f"Regulada BR: {bookmaker.regulada_br} | "
                f"Ativa: {bookmaker.ativa}"
            )

    finally:
        banco.close()


if __name__ == "__main__":
    executar_teste()