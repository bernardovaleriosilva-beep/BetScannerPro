from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.models.surebet import Surebet
from app.services.intelligence import enriquecer_surebet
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
    lucro_minimo: float = Query(
        default=0.0,
        ge=0,
        description="Lucro mínimo em porcentagem.",
    ),
    score_minimo: int = Query(
        default=0,
        ge=0,
        le=100,
        description="Opportunity Score mínimo.",
    ),
    mercado: str | None = Query(
        default=None,
        description="Filtra pelo mercado, por exemplo: h2h.",
    ),
    limite: int = Query(
        default=100,
        ge=1,
        le=500,
        description=(
            "Quantidade máxima de registros retornados."
        ),
    ),
    banco: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """
    Lista as oportunidades de surebet armazenadas.

    Permite filtrar por:
    - somente oportunidades ativas;
    - lucro mínimo;
    - Opportunity Score mínimo;
    - mercado;
    - limite de registros.
    """

    consulta = (
        banco.query(Surebet)
        .options(joinedload(Surebet.jogo))
    )

    if somente_ativas:
        consulta = consulta.filter(
            Surebet.ativa.is_(True)
        )

    if lucro_minimo > 0:
        consulta = consulta.filter(
            Surebet.lucro_percentual >= lucro_minimo
        )

    if mercado:
        mercado_normalizado = mercado.strip().lower()

        if mercado_normalizado:
            consulta = consulta.filter(
                Surebet.mercado == mercado_normalizado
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

    resultado: list[dict[str, Any]] = []

    for surebet in surebets:
        jogo = surebet.jogo

        dados_surebet = {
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

        surebet_enriquecida = enriquecer_surebet(
            dados_surebet
        )

        if (
            score_minimo > 0
            and surebet_enriquecida[
                "opportunity_score"
            ] < score_minimo
        ):
            continue

        resultado.append(surebet_enriquecida)

    return resultado