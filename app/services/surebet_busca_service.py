from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.bookmaker_fonte import BookmakerFonte
from app.models.odd import Odd
from app.services.intelligence_service import (
    enriquecer_surebet,
)
surebets.append(
    enriquecer_surebet(oportunidade)
)


@dataclass
class MelhorOdd:
    resultado: str
    odd: float
    casa: str
    odd_id: int
    bookmaker_fonte_id: int


def buscar_melhores_odds(
    banco: Session,
    jogo_id: int,
    mercado: str,
) -> list[MelhorOdd]:
    """
    Busca a melhor odd para cada resultado, considerando
    somente fontes ativas e autorizadas para comparação.
    """

    odds = (
        banco.query(Odd)
        .join(
            BookmakerFonte,
            Odd.bookmaker_fonte_id == BookmakerFonte.id,
        )
        .filter(
            Odd.jogo_id == jogo_id,
            Odd.mercado == mercado,
            Odd.odd > 1,
            Odd.bookmaker_fonte_id.isnot(None),
            BookmakerFonte.ativa.is_(True),
            BookmakerFonte.aceita_comparacao_br.is_(True),
        )
        .all()
    )

    melhores_por_resultado: dict[str, Odd] = {}

    for odd_registrada in odds:
        resultado = odd_registrada.resultado.strip()

        melhor_atual = melhores_por_resultado.get(resultado)

        if (
            melhor_atual is None
            or odd_registrada.odd > melhor_atual.odd
        ):
            melhores_por_resultado[resultado] = odd_registrada

    melhores = [
        MelhorOdd(
            resultado=odd_registrada.resultado,
            odd=float(odd_registrada.odd),
            casa=odd_registrada.casa,
            odd_id=odd_registrada.id,
            bookmaker_fonte_id=odd_registrada.bookmaker_fonte_id,
        )
        for odd_registrada in melhores_por_resultado.values()
    ]

    return sorted(
        melhores,
        key=lambda item: item.resultado.lower(),
    )