from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.models.surebet import Surebet
from database.database import get_db


router = APIRouter(
    prefix="/api/surebets",
    tags=["Surebets"],
)


@router.get("")
def listar_surebets(
    somente_ativas: bool = Query(
        default=True,
        description=(
            "Quando verdadeiro, retorna apenas "
            "as oportunidades ativas."
        ),
    ),
    limite: int = Query(
        default=100,
        ge=1,
        le=500,
        description="Quantidade máxima de registros retornados.",
    ),
    banco: Session = Depends(get_db),
) -> list[dict]:
    """
    Lista as oportunidades de surebet armazenadas.

    Por padrão, retorna apenas as oportunidades ativas,
    ordenadas pelo maior lucro percentual.
    """

    consulta = (
        banco.query(Surebet)
        .options(joinedload(Surebet.jogo))
    )

    if somente_ativas:
        consulta = consulta.filter(
            Surebet.ativa.is_(True)
        )

    surebets = (
        consulta
        .order_by(
            Surebet.lucro_percentual.desc(),
            Surebet.atualizada_em.desc(),
        )
        .limit(limite)
        .all()
    )

    resultado: list[dict] = []

    for surebet in surebets:
        jogo = surebet.jogo

        resultado.append(
            {
                "id": surebet.id,
                "jogo_id": surebet.jogo_id,
                "mandante": (
                    jogo.mandante
                    if jogo is not None
                    else None
                ),
                "visitante": (
                    jogo.visitante
                    if jogo is not None
                    else None
                ),
                "jogo": (
                    f"{jogo.mandante} x {jogo.visitante}"
                    if jogo is not None
                    else None
                ),
                "mercado": surebet.mercado,
                "soma_probabilidades": (
                    surebet.soma_probabilidades
                ),
                "lucro_percentual": (
                    surebet.lucro_percentual
                ),
                "investimento_total": (
                    surebet.investimento_total
                ),
                "retorno_garantido": (
                    surebet.retorno_garantido
                ),
                "lucro_estimado": round(
                    surebet.retorno_garantido
                    - surebet.investimento_total,
                    2,
                ),
                "snapshot": surebet.snapshot,
                "ativa": surebet.ativa,
                "criada_em": surebet.criada_em,
                "atualizada_em": surebet.atualizada_em,
            }
        )

    return resultado