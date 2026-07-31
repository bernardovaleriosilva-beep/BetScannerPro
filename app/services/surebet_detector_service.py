from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.services.surebet_busca_service import (
    MelhorOdd,
    buscar_melhores_odds,
)
from app.services.surebet_service import calcular_surebet


@dataclass
class OportunidadeSurebet:
    jogo_id: int
    mercado: str
    lucro_percentual: float
    retorno_garantido: float
    soma_probabilidades: float
    melhores_odds: list[MelhorOdd]
    stakes: list[float]


def detectar_surebet(
    banco: Session,
    jogo_id: int,
    mercado: str,
    banca_total: float,
) -> OportunidadeSurebet | None:
    """
    Busca as melhores odds de fontes aprovadas
    e verifica se existe uma arbitragem válida.
    """

    melhores_odds = buscar_melhores_odds(
        banco=banco,
        jogo_id=jogo_id,
        mercado=mercado,
    )

    if len(melhores_odds) < 2:
        return None

    fontes_utilizadas = {
        melhor.bookmaker_fonte_id
        for melhor in melhores_odds
    }

    if len(fontes_utilizadas) < 2:
        return None

    resultado = calcular_surebet(
        odds=[
            melhor.odd
            for melhor in melhores_odds
        ],
        banca_total=banca_total,
    )

    if not resultado.existe:
        return None

    return OportunidadeSurebet(
        jogo_id=jogo_id,
        mercado=mercado,
        lucro_percentual=resultado.lucro_percentual,
        retorno_garantido=resultado.retorno_garantido,
        soma_probabilidades=resultado.soma_probabilidades,
        melhores_odds=melhores_odds,
        stakes=resultado.stakes,
    )