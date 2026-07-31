from typing import Any

from sqlalchemy.orm import Session

from app.models.jogo import Jogo


def salvar_jogo(
    banco: Session,
    dados_jogo: dict[str, Any],
) -> Jogo:
    evento_id = dados_jogo.get("id")
    mandante = dados_jogo.get("home_team")
    visitante = dados_jogo.get("away_team")
    inicio = dados_jogo.get("commence_time")
    esporte = dados_jogo.get("sport_key", "nao_informado")

    if not evento_id:
        raise ValueError("O jogo não possui um ID de evento.")

    if not mandante or not visitante:
        raise ValueError("O jogo não possui mandante ou visitante.")

    if not inicio:
        raise ValueError("O jogo não possui data de início.")

    jogo_existente = (
        banco.query(Jogo)
        .filter(Jogo.evento_id == evento_id)
        .first()
    )

    if jogo_existente:
        jogo_existente.mandante = mandante
        jogo_existente.visitante = visitante
        jogo_existente.inicio = inicio
        jogo_existente.esporte = esporte

        banco.commit()
        banco.refresh(jogo_existente)

        return jogo_existente

    novo_jogo = Jogo(
        evento_id=evento_id,
        mandante=mandante,
        visitante=visitante,
        inicio=inicio,
        esporte=esporte,
        status="agendado",
        ativo=True,
    )

    banco.add(novo_jogo)
    banco.commit()
    banco.refresh(novo_jogo)

    return novo_jogo