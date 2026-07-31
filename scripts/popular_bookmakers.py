from database.database import SessionLocal
from app.models.bookmaker import Bookmaker


BOOKMAKERS = [
    {
        "nome": "Betano",
        "api_nome": "betano",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://betano.bet.br",
    },
    {
        "nome": "Bet365",
        "api_nome": "bet365",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://bet365.bet.br",
    },
    {
        "nome": "Sportingbet",
        "api_nome": "sportingbet",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://sportingbet.bet.br",
    },
    {
        "nome": "Superbet",
        "api_nome": "superbet",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://superbet.bet.br",
    },
    {
        "nome": "KTO",
        "api_nome": "kto",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://kto.bet.br",
    },
    {
        "nome": "EstrelaBet",
        "api_nome": "estrelabet",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://estrelabet.bet.br",
    },
    {
        "nome": "Novibet",
        "api_nome": "novibet",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://novibet.bet.br",
    },
    {
        "nome": "Betnacional",
        "api_nome": "betnacional",
        "pais": "Brasil",
        "regulada_br": True,
        "ativa": True,
        "site": "https://betnacional.bet.br",
    },
]


def popular_bookmakers():
    banco = SessionLocal()

    inseridas = 0
    atualizadas = 0

    try:
        for dados in BOOKMAKERS:
            bookmaker = (
                banco.query(Bookmaker)
                .filter(Bookmaker.api_nome == dados["api_nome"])
                .first()
            )

            if bookmaker is None:
                bookmaker = Bookmaker(**dados)
                banco.add(bookmaker)
                inseridas += 1
                continue

            bookmaker.nome = dados["nome"]
            bookmaker.pais = dados["pais"]
            bookmaker.regulada_br = dados["regulada_br"]
            bookmaker.ativa = dados["ativa"]
            bookmaker.site = dados["site"]

            atualizadas += 1

        banco.commit()

        print("Bookmakers processadas com sucesso.")
        print(f"Inseridas: {inseridas}")
        print(f"Atualizadas: {atualizadas}")
        print(f"Total configurado: {len(BOOKMAKERS)}")

    except Exception as erro:
        banco.rollback()
        print(f"Erro ao popular bookmakers: {erro}")
        raise

    finally:
        banco.close()


if __name__ == "__main__":
    popular_bookmakers()