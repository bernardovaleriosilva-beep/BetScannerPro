from database.database import SessionLocal

from app.models.bookmaker_fonte import BookmakerFonte
from app.models.odd import Odd
from app.services.surebet_busca_service import buscar_melhores_odds


def executar_teste() -> None:
    banco = SessionLocal()

    try:
        primeira_odd_aprovada = (
            banco.query(Odd)
            .join(
                BookmakerFonte,
                Odd.bookmaker_fonte_id == BookmakerFonte.id,
            )
            .filter(
                Odd.bookmaker_fonte_id.isnot(None),
                BookmakerFonte.ativa.is_(True),
                BookmakerFonte.aceita_comparacao_br.is_(True),
            )
            .order_by(Odd.id.desc())
            .first()
        )

        if primeira_odd_aprovada is None:
            print(
                "\nNenhuma odd de fonte aprovada "
                "foi encontrada no banco."
            )
            return

        melhores = buscar_melhores_odds(
            banco=banco,
            jogo_id=primeira_odd_aprovada.jogo_id,
            mercado=primeira_odd_aprovada.mercado,
        )

        print(
            f"\nJogo ID: {primeira_odd_aprovada.jogo_id} | "
            f"Mercado: {primeira_odd_aprovada.mercado}\n"
        )

        for melhor in melhores:
            print(
                f"Resultado: {melhor.resultado} | "
                f"Odd: {melhor.odd} | "
                f"Casa: {melhor.casa} | "
                f"Fonte ID: {melhor.bookmaker_fonte_id} | "
                f"Odd ID: {melhor.odd_id}"
            )

        print(
            f"\nResultados encontrados: {len(melhores)}"
        )

        assert len(melhores) >= 2

        for melhor in melhores:
            assert melhor.bookmaker_fonte_id is not None
            assert melhor.casa == "Betano (UK)"

        print("\nFiltro de fontes aprovadas validado.")

    finally:
        banco.close()


if __name__ == "__main__":
    executar_teste()