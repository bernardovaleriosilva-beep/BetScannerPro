from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.surebet import Surebet


def montar_snapshot(
    oportunidade: Any,
) -> list[dict[str, Any]]:
    """
    Cria uma cópia dos dados utilizados na oportunidade.

    A ordem das stakes acompanha a ordem de melhores_odds.
    """

    if len(oportunidade.melhores_odds) != len(oportunidade.stakes):
        raise ValueError(
            "A quantidade de melhores odds deve ser igual "
            "à quantidade de stakes."
        )

    snapshot: list[dict[str, Any]] = []

    for melhor_odd, stake in zip(
        oportunidade.melhores_odds,
        oportunidade.stakes,
    ):
        snapshot.append(
            {
                "resultado": melhor_odd.resultado,
                "odd": float(melhor_odd.odd),
                "casa": melhor_odd.casa,
                "odd_id": melhor_odd.odd_id,
                "bookmaker_fonte_id": (
                    melhor_odd.bookmaker_fonte_id
                ),
                "stake": float(stake),
                "retorno_estimado": round(
                    float(stake) * float(melhor_odd.odd),
                    2,
                ),
            }
        )

    return snapshot


def buscar_surebet_ativa(
    banco: Session,
    jogo_id: int,
    mercado: str,
) -> Surebet | None:
    """
    Procura uma oportunidade ativa para o jogo e mercado.
    """

    return (
        banco.query(Surebet)
        .filter(
            Surebet.jogo_id == jogo_id,
            Surebet.mercado == mercado,
            Surebet.ativa.is_(True),
        )
        .order_by(Surebet.id.desc())
        .first()
    )


def salvar_ou_atualizar_surebet(
    banco: Session,
    oportunidade: Any,
    investimento_total: float,
) -> Surebet:
    """
    Salva uma nova surebet ou atualiza a oportunidade ativa
    existente para o mesmo jogo e mercado.
    """

    if investimento_total <= 0:
        raise ValueError(
            "O investimento total deve ser maior que zero."
        )

    if oportunidade.soma_probabilidades >= 1:
        raise ValueError(
            "A oportunidade informada não representa uma surebet."
        )

    snapshot = montar_snapshot(oportunidade)

    surebet = buscar_surebet_ativa(
        banco=banco,
        jogo_id=oportunidade.jogo_id,
        mercado=oportunidade.mercado,
    )

    if surebet is None:
        surebet = Surebet(
            jogo_id=oportunidade.jogo_id,
            mercado=oportunidade.mercado,
            soma_probabilidades=(
                oportunidade.soma_probabilidades
            ),
            lucro_percentual=(
                oportunidade.lucro_percentual
            ),
            investimento_total=investimento_total,
            retorno_garantido=(
                oportunidade.retorno_garantido
            ),
            snapshot=snapshot,
            ativa=True,
            criada_em=datetime.utcnow(),
            atualizada_em=datetime.utcnow(),
        )

        banco.add(surebet)

    else:
        surebet.soma_probabilidades = (
            oportunidade.soma_probabilidades
        )
        surebet.lucro_percentual = (
            oportunidade.lucro_percentual
        )
        surebet.investimento_total = investimento_total
        surebet.retorno_garantido = (
            oportunidade.retorno_garantido
        )
        surebet.snapshot = snapshot
        surebet.ativa = True
        surebet.atualizada_em = datetime.utcnow()

    banco.commit()
    banco.refresh(surebet)

    return surebet


def desativar_surebet(
    banco: Session,
    jogo_id: int,
    mercado: str,
) -> bool:
    """
    Desativa a oportunidade quando ela deixa de existir.

    Retorna True quando alguma oportunidade foi desativada.
    """

    surebet = buscar_surebet_ativa(
        banco=banco,
        jogo_id=jogo_id,
        mercado=mercado,
    )

    if surebet is None:
        return False

    surebet.ativa = False
    surebet.atualizada_em = datetime.utcnow()

    banco.commit()

    return True