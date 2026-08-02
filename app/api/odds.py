from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    status,
)
from sqlalchemy.orm import Session

from app.models.odd import Odd
from app.services.estatisticas_service import (
    gerar_estatisticas_odd,
)
from app.services.historico_service import (
    listar_historico,
)
from app.services.prediction_service import (
    gerar_previsao_odd,
)
from database.database import get_db


router = APIRouter(
    prefix="/api/odds",
    tags=["Odds"],
)


def buscar_odd_ou_404(
    banco: Session,
    odd_id: int,
) -> Odd:
    """
    Busca uma odd pelo ID.

    Retorna HTTP 404 quando o registro
    não for encontrado.
    """

    odd = (
        banco.query(Odd)
        .filter(
            Odd.id == odd_id,
        )
        .first()
    )

    if odd is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Odd não encontrada.",
        )

    return odd


def serializar_historico(
    historico: list[Any],
) -> list[dict[str, Any]]:
    """
    Converte os registros do SQLAlchemy
    para objetos serializáveis pela API.
    """

    return [
        {
            "id": item.id,
            "odd_id": item.odd_id,
            "valor": float(item.valor),
            "data_hora": item.data_hora,
        }
        for item in historico
    ]


@router.get("/{odd_id}/historico")
def obter_historico_odd(
    odd_id: int = Path(
        ...,
        ge=1,
        description="Identificador da odd.",
    ),
    banco: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """
    Retorna somente o histórico da odd.

    Esta rota mantém o formato antigo para
    não quebrar o gráfico já existente.
    """

    buscar_odd_ou_404(
        banco=banco,
        odd_id=odd_id,
    )

    historico = listar_historico(
        banco=banco,
        odd_id=odd_id,
    )

    return serializar_historico(
        historico,
    )


@router.get("/{odd_id}/historico/analise")
def obter_analise_historico_odd(
    odd_id: int = Path(
        ...,
        ge=1,
        description="Identificador da odd.",
    ),
    banco: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Retorna os dados analíticos completos da odd:

    - informações atuais;
    - histórico cronológico;
    - estatísticas temporais;
    - tendência;
    - volatilidade;
    - estimativa determinística baseada
      no histórico recente.
    """

    odd = buscar_odd_ou_404(
        banco=banco,
        odd_id=odd_id,
    )

    historico = listar_historico(
        banco=banco,
        odd_id=odd_id,
    )

    estatisticas = gerar_estatisticas_odd(
        banco=banco,
        odd_id=odd_id,
    )

    previsao = gerar_previsao_odd(
        banco=banco,
        odd_id=odd_id,
    )

    return {
        "odd": {
            "id": odd.id,
            "jogo_id": odd.jogo_id,
            "bookmaker_fonte_id": (
                odd.bookmaker_fonte_id
            ),
            "casa": odd.casa,
            "mercado": odd.mercado,
            "resultado": odd.resultado,
            "valor_atual": float(odd.odd),
            "ultima_atualizacao": (
                odd.ultima_atualizacao
            ),
        },
        "historico": serializar_historico(
            historico,
        ),
        "estatisticas": estatisticas,
        "previsao": previsao,
    }
    