from sqlalchemy.orm import Session

from app.models.odd import Odd
from app.services.historico_service import registrar_historico


def salvar_odd(
    banco: Session,
    jogo_id: int,
    bookmaker_fonte_id: int,
    casa: str,
    mercado: str,
    resultado: str,
    odd: float,
) -> Odd:
    """
    Cria ou atualiza uma odd de uma fonte específica.

    Uma odd é identificada pela combinação:

    - jogo;
    - fonte da bookmaker;
    - mercado;
    - resultado.
    """

    odd_existente = (
        banco.query(Odd)
        .filter(
            Odd.jogo_id == jogo_id,
            Odd.bookmaker_fonte_id == bookmaker_fonte_id,
            Odd.mercado == mercado,
            Odd.resultado == resultado,
        )
        .first()
    )

    if odd_existente is not None:
        # Mantém o nome de exibição atualizado.
        odd_existente.casa = casa

        if odd_existente.odd == odd:
            banco.commit()
            banco.refresh(odd_existente)

            return odd_existente

        registrar_historico(
            banco=banco,
            odd_id=odd_existente.id,
            valor=odd,
        )

        odd_existente.odd = odd

        banco.commit()
        banco.refresh(odd_existente)

        return odd_existente

    nova_odd = Odd(
        jogo_id=jogo_id,
        bookmaker_fonte_id=bookmaker_fonte_id,
        casa=casa,
        mercado=mercado,
        resultado=resultado,
        odd=odd,
    )

    banco.add(nova_odd)
    banco.commit()
    banco.refresh(nova_odd)

    registrar_historico(
        banco=banco,
        odd_id=nova_odd.id,
        valor=nova_odd.odd,
    )

    return nova_odd