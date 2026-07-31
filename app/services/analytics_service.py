from collections import Counter

from sqlalchemy.orm import Session

from app.models.jogo import Jogo
from app.models.odd import Odd


def obter_analytics(db: Session):
    total_jogos = db.query(Jogo).count()
    total_odds = db.query(Odd).count()

    odds = db.query(Odd).all()

    contador_mercados = Counter()
    contador_casas = Counter()

    for odd in odds:
        if odd.mercado:
            contador_mercados[odd.mercado] += 1

        if odd.casa:
            contador_casas[odd.casa] += 1

    mercados = [
        {
            "nome": nome,
            "quantidade": quantidade,
        }
        for nome, quantidade in contador_mercados.most_common()
    ]

    casas = [
        {
            "nome": nome,
            "quantidade": quantidade,
        }
        for nome, quantidade in contador_casas.most_common(10)
    ]

    return {
        "resumo": {
            "jogos": total_jogos,
            "odds": total_odds,
            "mercados": len(contador_mercados),
            "casas": len(contador_casas),
        },
        "mercados": mercados,
        "casas": casas,
    }