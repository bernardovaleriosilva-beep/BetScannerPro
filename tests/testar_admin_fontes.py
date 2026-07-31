from database.database import SessionLocal

from app.services.bookmaker_fonte_admin_service import listar_fontes


def executar_teste() -> None:
    banco = SessionLocal()

    try:
        fontes = listar_fontes(
            banco=banco,
            somente_pendentes=True,
        )

        print(
            f"\nFontes pendentes encontradas: {len(fontes)}\n"
        )

        for fonte in fontes:
            print(
                f"ID: {fonte.id} | "
                f"API: {fonte.api_nome} | "
                f"Nome: {fonte.nome_exibicao} | "
                f"Bookmaker ID: {fonte.bookmaker_id} | "
                f"Ativa: {fonte.ativa} | "
                f"Aprovada BR: {fonte.aceita_comparacao_br}"
            )

    finally:
        banco.close()


if __name__ == "__main__":
    executar_teste()