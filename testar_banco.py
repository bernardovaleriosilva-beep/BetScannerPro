from database.database import Base, SessionLocal, engine

from app.models.jogo import Jogo
from app.models.odd import Odd
from app.providers.the_odds_api import obter_dados_api
from app.services.jogo_service import salvar_jogo
from app.services.odd_service import salvar_odd


Base.metadata.create_all(bind=engine)


def main():
    banco = SessionLocal()

    try:
        jogos = obter_dados_api()

        if not jogos:
            print("Nenhum jogo encontrado.")
            return

        jogo_salvo = salvar_jogo(
            banco=banco,
            dados_jogo=jogos[0],
        )

        print("Jogo salvo com sucesso:")
        print(f"ID interno: {jogo_salvo.id}")
        print(f"Evento: {jogo_salvo.evento_id}")
        print(
            f"Partida: "
            f"{jogo_salvo.mandante} x {jogo_salvo.visitante}"
        )

        quantidade_odds = 0

        for casa in jogos[0].get("bookmakers", []):
            nome_casa = casa.get(
                "title",
                "Casa não informada",
            )

            for mercado in casa.get("markets", []):
                nome_mercado = mercado.get(
                    "key",
                    "mercado_nao_informado",
                )

                for resultado in mercado.get("outcomes", []):
                    nome_resultado = resultado.get("name")
                    valor_odd = resultado.get("price")

                    if not nome_resultado or valor_odd is None:
                        continue

                    try:
                        valor_odd = float(valor_odd)
                    except (TypeError, ValueError):
                        continue

                    if valor_odd <= 1:
                        continue

                    salvar_odd(
                        banco=banco,
                        jogo_id=jogo_salvo.id,
                        casa=nome_casa,
                        mercado=nome_mercado,
                        resultado=nome_resultado,
                        odd=valor_odd,
                    )

                    quantidade_odds += 1

        print(f"Odds processadas: {quantidade_odds}")

    finally:
        banco.close()


if __name__ == "__main__":
    main()