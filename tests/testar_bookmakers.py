from database.database import SessionLocal

from app.services.bookmaker_service import (
    bookmaker_permitida,
    buscar_por_api_nome,
)


def testar():
    banco = SessionLocal()

    try:
        api_nome = "betano"

        bookmaker = buscar_por_api_nome(
            banco,
            api_nome,
        )

        if bookmaker:
            print(f"Nome: {bookmaker.nome}")
            print(f"API: {bookmaker.api_nome}")
            print(f"Ativa: {bookmaker.ativa}")
            print(f"Regulada: {bookmaker.regulada_br}")

        print(
            f"Permitida: "
            f"{bookmaker_permitida(banco, api_nome)}"
        )

    finally:
        banco.close()


if __name__ == "__main__":
    testar()