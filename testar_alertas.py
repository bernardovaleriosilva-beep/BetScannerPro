from database.database import SessionLocal
from app.models.alerta import Alerta
from app.models.odd import Odd
from app.models.jogo import Jogo


def listar_alertas():
    banco = SessionLocal()

    try:
        alertas = (
            banco.query(Alerta)
            .order_by(Alerta.criado_em.desc())
            .all()
        )

        if not alertas:
            print("Nenhum alerta encontrado no banco.")
            return

        print(f"\nTotal de alertas encontrados: {len(alertas)}\n")

        for alerta in alertas:
            odd = alerta.odd
            jogo = odd.jogo if odd else None

            print("-" * 70)
            print(f"ID do alerta: {alerta.id}")
            print(f"Data: {alerta.criado_em}")
            print(f"Variação: {alerta.variacao:.2f}%")
            print(f"Mensagem: {alerta.mensagem}")

            if odd:
                print(f"Casa: {odd.casa}")
                print(f"Mercado: {odd.mercado}")
                print(f"Resultado: {odd.resultado}")
                print(f"Odd atual: {odd.odd}")

            if jogo:
                print(f"Jogo: {jogo.mandante} x {jogo.visitante}")

        print("-" * 70)

    except Exception as erro:
        print(f"Erro ao consultar alertas: {erro}")

    finally:
        banco.close()


if __name__ == "__main__":
    listar_alertas()