from database.database import SessionLocal
from app.services.consulta_alertas_service import listar_alertas_recentes


def testar_consulta():
    banco = SessionLocal()

    try:
        alertas = listar_alertas_recentes(
            banco=banco,
            limite=10,
        )

        if not alertas:
            print("Nenhum alerta encontrado.")
            return

        print(f"\nForam encontrados {len(alertas)} alertas.\n")

        for alerta in alertas:
            print("=" * 70)
            print(f"ID: {alerta.id}")
            print(f"Data: {alerta.criado_em}")
            print(f"Variação: {alerta.variacao:.2f}%")
            print(f"Mensagem: {alerta.mensagem}")

            if alerta.odd:
                print(f"Casa: {alerta.odd.casa}")
                print(f"Mercado: {alerta.odd.mercado}")
                print(f"Resultado: {alerta.odd.resultado}")
                print(f"Odd: {alerta.odd.odd}")

                if alerta.odd.jogo:
                    print(
                        f"Jogo: "
                        f"{alerta.odd.jogo.mandante} x "
                        f"{alerta.odd.jogo.visitante}"
                    )

    finally:
        banco.close()


if __name__ == "__main__":
    testar_consulta()