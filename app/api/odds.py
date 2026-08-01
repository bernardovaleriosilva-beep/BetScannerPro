
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.models.odd import Odd
from app.services.historico_service import listar_historico
from database.database import get_db


router = APIRouter(
    prefix="/api/odds",
    tags=["Odds"],
)


@router.get("/{odd_id}/historico")
def obter_historico_odd(
    odd_id: int,
    banco: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    odd = (
        banco.query(Odd)
        .filter(Odd.id == odd_id)
        .first()
    )

    if odd is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Odd não encontrada.",
        )

    historico = listar_historico(
        banco=banco,
        odd_id=odd_id,
    )

    return [
        {
            "id": item.id,
            "odd_id": item.odd_id,
            "valor": item.valor,
            "data_hora": item.data_hora,
        }
        for item in historico
    ]