from sqlalchemy.orm import Session

from app.models.jogo import Jogo
from app.models.odd import Odd


def obter_analytics(db: Session):
    total_jogos = db.query(Jogo).count()
    total_odds = db.query(Odd).count()

    mercados = (
        db.query(Odd.mercado)
        .distinct()
        .all()
    )

    casas = (
        db.query(Odd.casa)
        .distinct()
        .all()
    )

    return {
        "resumo": {
            "jogos": total_jogos,
            "odds": total_odds,
            "mercados": len(mercados),
            "casas": len(casas),
        },

        "mercados": [
            {
                "nome": mercado[0],
                "quantidade": db.query(Odd)
                .filter(Odd.mercado == mercado[0])
                .count(),
            }
            for mercado in mercados
        ],

        "casas": [
            {
                "nome": casa[0],
                "quantidade": db.query(Odd)
                .filter(Odd.casa == casa[0])
                .count(),
            }
            for casa in casas
        ],
    }