from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.bookmaker_fonte import BookmakerFonte
from app.models.jogo import Jogo
from app.models.odd import Odd
from app.models.surebet import Surebet
from app.services.decision_engine import (
    decidir_surebet,
)
from app.services.historico_service import (
    listar_historico,
)
from app.services.intelligence_service import (
    enriquecer_surebet,
    gerar_resumo_inteligente,
)
from app.services.surebet_engine import (
    analisar_surebet,
)
from app.services.trend_engine import (
    calcular_trend,
)
from app.services.trend_intelligence import (
    analisar_trend,
)
from database.database import get_db


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
)


def normalizar_numero(
    valor: Any,
) -> float:
    """
    Converte um valor em número de forma segura.
    """

    try:
        return float(valor or 0)
    except (
        TypeError,
        ValueError,
    ):
        return 0.0


def normalizar_inteiro(
    valor: Any,
) -> int | None:
    """
    Converte um valor em inteiro.

    Retorna None quando o valor for inválido.
    """

    try:
        return int(valor)
    except (
        TypeError,
        ValueError,
    ):
        return None


def serializar_jogo(
    jogo: Jogo,
) -> dict[str, Any]:
    """
    Converte um registro de jogo em dicionário.
    """

    return {
        "id": jogo.id,
        "evento_id": jogo.evento_id,
        "esporte": jogo.esporte,
        "mandante": jogo.mandante,
        "visitante": jogo.visitante,
        "inicio": jogo.inicio,
        "status": jogo.status,
        "ativo": jogo.ativo,
    }


def serializar_surebet(
    surebet: Surebet,
) -> dict[str, Any]:
    """
    Converte uma surebet do banco em dicionário
    compatível com os motores de inteligência.
    """

    lucro_estimado = (
        normalizar_numero(
            surebet.retorno_garantido,
        )
        - normalizar_numero(
            surebet.investimento_total,
        )
    )

    snapshot = (
        surebet.snapshot
        if isinstance(
            surebet.snapshot,
            list,
        )
        else []
    )

    return {
        "id": surebet.id,
        "jogo_id": surebet.jogo_id,
        "mercado": surebet.mercado,
        "soma_probabilidades": normalizar_numero(
            surebet.soma_probabilidades,
        ),
        "lucro_percentual": normalizar_numero(
            surebet.lucro_percentual,
        ),
        "investimento_total": normalizar_numero(
            surebet.investimento_total,
        ),
        "retorno_garantido": normalizar_numero(
            surebet.retorno_garantido,
        ),
        "lucro_estimado": round(
            lucro_estimado,
            2,
        ),
        "snapshot": snapshot,
        "ativa": bool(
            surebet.ativa,
        ),
        "criada_em": surebet.criada_em,
        "atualizada_em": surebet.atualizada_em,
    }


def extrair_valores_historico(
    historico: list[Any],
) -> list[float]:
    """
    Extrai valores válidos do histórico
    em ordem cronológica.
    """

    valores: list[float] = []

    for item in historico:
        try:
            valores.append(
                float(item.valor),
            )
        except (
            TypeError,
            ValueError,
        ):
            continue

    return valores


def gerar_analise_odd_snapshot(
    banco: Session,
    aposta: dict[str, Any],
) -> dict[str, Any]:
    """
    Enriquece uma odd do snapshot com:

    - histórico disponível;
    - Trend Engine;
    - Trend Intelligence.
    """

    odd_id = normalizar_inteiro(
        aposta.get("odd_id"),
    )

    if odd_id is None:
        trend = calcular_trend([])

        return {
            **aposta,
            "trend": trend,
            "trend_intelligence": analisar_trend(
                trend,
            ),
            "quantidade_registros_historicos": 0,
        }

    odd = (
        banco.query(Odd)
        .filter(
            Odd.id == odd_id,
        )
        .first()
    )

    if odd is None:
        trend = calcular_trend([])

        return {
            **aposta,
            "odd_id": odd_id,
            "trend": trend,
            "trend_intelligence": analisar_trend(
                trend,
            ),
            "quantidade_registros_historicos": 0,
        }

    historico = listar_historico(
        banco=banco,
        odd_id=odd_id,
    )

    valores_historico = (
        extrair_valores_historico(
            historico,
        )
    )

    trend = calcular_trend(
        valores_historico,
    )

    trend_intelligence = analisar_trend(
        trend,
    )

    return {
        **aposta,
        "odd_id": odd.id,
        "valor_atual": normalizar_numero(
            odd.odd,
        ),
        "ultima_atualizacao": (
            odd.ultima_atualizacao
        ),
        "trend": trend,
        "trend_intelligence": (
            trend_intelligence
        ),
        "quantidade_registros_historicos": (
            len(valores_historico)
        ),
    }


def enriquecer_surebet_com_tendencias(
    banco: Session,
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Enriquece a surebet com:

    - análise das odds;
    - Surebet Intelligence;
    - Decision Engine.
    """

    snapshot = (
        surebet.get("snapshot")
        if isinstance(
            surebet.get("snapshot"),
            list,
        )
        else []
    )

    odds_analisadas = [
        gerar_analise_odd_snapshot(
            banco=banco,
            aposta=aposta,
        )
        for aposta in snapshot
        if isinstance(
            aposta,
            dict,
        )
    ]

    surebet_intelligence = analisar_surebet(
        odds_analisadas,
    )

    surebet_enriquecida = {
        **surebet,
        "snapshot": odds_analisadas,
        "odds_analisadas": len(
            odds_analisadas,
        ),
        "surebet_intelligence": (
            surebet_intelligence
        ),
        "surebet_intelligence_score": (
            normalizar_numero(
                surebet_intelligence.get(
                    "score",
                    0,
                )
            )
        ),
        "prioridade_surebet": (
            surebet_intelligence.get(
                "prioridade",
                "SEM_DADOS",
            )
        ),
    }

    decision = decidir_surebet(
        surebet_enriquecida,
    )

    return {
        **surebet_enriquecida,
        "decision": decision,
        "decision_score": normalizar_numero(
            decision.get(
                "confianca",
                0,
            )
        ),
        "decision_action": decision.get(
            "acao",
            "SEM_ACAO",
        ),
        "decision_priority": decision.get(
            "prioridade",
            "SEM_DADOS",
        ),
        "decision_reason": decision.get(
            "motivo",
            "Nenhuma justificativa disponível.",
        ),
    }


def obter_chave_ordenacao(
    surebet: dict[str, Any],
) -> tuple[
    float,
    float,
    float,
    float,
    float,
]:
    """
    Ordena pelas métricas mais relevantes:

    1. Decision Score;
    2. Surebet Intelligence Score;
    3. Opportunity Intelligence Score;
    4. Opportunity Score;
    5. Lucro percentual.
    """

    return (
        normalizar_numero(
            surebet.get(
                "decision_score",
                0,
            ),
        ),
        normalizar_numero(
            surebet.get(
                "surebet_intelligence_score",
                0,
            ),
        ),
        normalizar_numero(
            surebet.get(
                "opportunity_intelligence_score",
                0,
            ),
        ),
        normalizar_numero(
            surebet.get(
                "opportunity_score",
                0,
            ),
        ),
        normalizar_numero(
            surebet.get(
                "lucro_percentual",
                0,
            ),
        ),
    )


@router.get("")
def obter_dashboard(
    banco: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Retorna o dashboard unificado do BetScanner Pro.

    Preserva os contadores usados pelo frontend
    e inclui jogos, surebets, análises e decisões.
    """

    quantidade_jogos = (
        banco.query(
            func.count(Jogo.id),
        )
        .scalar()
        or 0
    )

    quantidade_odds = (
        banco.query(
            func.count(Odd.id),
        )
        .scalar()
        or 0
    )

    quantidade_surebets_ativas = (
        banco.query(
            func.count(Surebet.id),
        )
        .filter(
            Surebet.ativa.is_(True),
        )
        .scalar()
        or 0
    )

    quantidade_fontes_aprovadas = (
        banco.query(
            func.count(
                BookmakerFonte.id,
            ),
        )
        .filter(
            BookmakerFonte.ativa.is_(True),
            BookmakerFonte
            .aceita_comparacao_br
            .is_(True),
        )
        .scalar()
        or 0
    )

    ultima_atualizacao_surebet = (
        banco.query(
            func.max(
                Surebet.atualizada_em,
            ),
        )
        .scalar()
    )

    ultima_atualizacao_odd = (
        banco.query(
            func.max(
                Odd.ultima_atualizacao,
            ),
        )
        .scalar()
    )

    datas_disponiveis = [
        data
        for data in (
            ultima_atualizacao_surebet,
            ultima_atualizacao_odd,
        )
        if data is not None
    ]

    ultima_atualizacao: datetime | None = (
        max(datas_disponiveis)
        if datas_disponiveis
        else None
    )

    jogos_banco = (
        banco.query(Jogo)
        .filter(
            Jogo.ativo.is_(True),
        )
        .order_by(
            Jogo.inicio.asc(),
            Jogo.id.asc(),
        )
        .all()
    )

    surebets_banco = (
        banco.query(Surebet)
        .filter(
            Surebet.ativa.is_(True),
        )
        .order_by(
            Surebet.atualizada_em.desc(),
            Surebet.id.desc(),
        )
        .all()
    )

    jogos_lista = [
        serializar_jogo(jogo)
        for jogo in jogos_banco
    ]

    surebets_brutas = [
        serializar_surebet(surebet)
        for surebet in surebets_banco
    ]

    surebets_enriquecidas = [
        enriquecer_surebet(
            surebet,
        )
        for surebet in surebets_brutas
    ]

    surebets = [
        enriquecer_surebet_com_tendencias(
            banco=banco,
            surebet=surebet,
        )
        for surebet in surebets_enriquecidas
    ]

    surebets.sort(
        key=obter_chave_ordenacao,
        reverse=True,
    )

    intelligence = gerar_resumo_inteligente(
        surebets,
    )

    melhor_surebet = (
        surebets[0]
        if surebets
        else None
    )

    quantidade_executar = sum(
        1
        for surebet in surebets
        if surebet.get(
            "decision_action",
        )
        == "EXECUTAR"
    )

    quantidade_aguardar = sum(
        1
        for surebet in surebets
        if surebet.get(
            "decision_action",
        )
        == "AGUARDAR"
    )

    quantidade_descartar = sum(
        1
        for surebet in surebets
        if surebet.get(
            "decision_action",
        )
        == "DESCARTAR"
    )

    return {
        # Contadores preservados.
        "jogos": int(
            quantidade_jogos,
        ),
        "odds": int(
            quantidade_odds,
        ),
        "surebets_ativas": int(
            quantidade_surebets_ativas,
        ),
        "fontes_aprovadas": int(
            quantidade_fontes_aprovadas,
        ),
        "ultima_atualizacao": (
            ultima_atualizacao
        ),

        # Dados detalhados.
        "jogos_lista": jogos_lista,
        "surebets": surebets,
        "melhor_surebet": melhor_surebet,
        "total_jogos": len(
            jogos_lista,
        ),
        "total_surebets": len(
            surebets,
        ),

        # Resumo das decisões.
        "decisoes": {
            "executar": quantidade_executar,
            "aguardar": quantidade_aguardar,
            "descartar": quantidade_descartar,
        },

        # Intelligence Engine.
        "analytics": intelligence,
        "summary": intelligence.get(
            "summary",
            {},
        ),
        "insights": intelligence.get(
            "insights",
            [],
        ),
        "scanner_status": intelligence.get(
            "scanner_status",
            "Sem dados",
        ),

        "configuracao": {
            "origem": "postgresql",
            "ordenacao": [
                "decision_score",
                "surebet_intelligence_score",
                "opportunity_intelligence_score",
                "opportunity_score",
                "lucro_percentual",
            ],
        },
    }
    