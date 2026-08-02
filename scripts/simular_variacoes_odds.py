from app.models.odd import Odd
from app.services.odd_service import salvar_odd
from database.database import SessionLocal


INCREMENTOS = {
    1: 0.04,
    5: 0.05,
    6: 0.06,
}


def simular_variacoes() -> None:
    banco = SessionLocal()

    try:
        for odd_id, incremento in INCREMENTOS.items():
            odd = (
                banco.query(Odd)
                .filter(Odd.id == odd_id)
                .first()
            )

            if odd is None:
                print(
                    f"Odd {odd_id} não encontrada."
                )
                continue

            valor_anterior = float(odd.odd)

            novo_valor = round(
                valor_anterior + incremento,
                2,
            )

            salvar_odd(
                banco=banco,
                jogo_id=odd.jogo_id,
                bookmaker_fonte_id=(
                    odd.bookmaker_fonte_id
                ),
                casa=odd.casa,
                mercado=odd.mercado,
                resultado=odd.resultado,
                odd=novo_valor,
            )

            print(
                f"Odd {odd_id}: "
                f"{valor_anterior:.2f} -> "
                f"{novo_valor:.2f}"
            )

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()


if __name__ == "__main__":
    simular_variacoes()