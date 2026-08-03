from typing import Any


def _normalizar_numero(
    valor: Any,
) -> float:
    """
    Converte um valor em float com segurança.
    """

    try:
        return float(valor or 0)
    except (
        TypeError,
        ValueError,
    ):
        return 0.0


def _normalizar_inteiro(
    valor: Any,
) -> int:
    """
    Converte um valor em inteiro não negativo.
    """

    try:
        numero = int(
            float(valor or 0),
        )
    except (
        TypeError,
        ValueError,
    ):
        return 0

    return max(
        numero,
        0,
    )


def _normalizar_texto(
    valor: Any,
    padrao: str,
) -> str:
    """
    Normaliza um campo textual.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    """
    Retorna uma lista válida.
    """

    return (
        valor
        if isinstance(
            valor,
            list,
        )
        else []
    )


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro do intervalo.
    """

    return max(
        minimo,
        min(
            maximo,
            valor,
        ),
    )


def _classificar_confianca(
    score: float,
) -> str:
    """
    Classifica o nível de confiança preditiva.
    """

    if score >= 90:
        return "MUITO_ALTA"

    if score >= 75:
        return "ALTA"

    if score >= 55:
        return "MEDIA"

    if score >= 35:
        return "BAIXA"

    return "MUITO_BAIXA"


def _obter_direcao_mercado(
    tendencias_subindo: int,
    tendencias_caindo: int,
    total_odds: int,
) -> str:
    """
    Consolida a direção das odds da surebet.
    """

    if total_odds <= 0:
        return "SEM_DADOS"

    if tendencias_subindo == total_odds:
        return "FORTALECENDO"

    if tendencias_caindo == total_odds:
        return "ENFRAQUECENDO"

    if tendencias_subindo > tendencias_caindo:
        return "TENDENCIA_POSITIVA"

    if tendencias_caindo > tendencias_subindo:
        return "TENDENCIA_NEGATIVA"

    return "ESTAVEL"


def _obter_acao_recomendada(
    score: float,
    decisao_atual: str,
    direcao_mercado: str,
    volatilidade: str,
) -> str:
    """
    Gera a ação recomendada pelo centro preditivo.

    A decisão é apenas uma estimativa operacional,
    baseada nos indicadores já calculados.
    """

    if decisao_atual == "DESCARTAR":
        return "DESCARTAR"

    if (
        score >= 80
        and direcao_mercado
        not in {
            "ENFRAQUECENDO",
            "TENDENCIA_NEGATIVA",
        }
        and volatilidade != "ALTA"
    ):
        return "EXECUTAR"

    if score >= 55:
        return "MONITORAR"

    return "AGUARDAR"


def _estimar_tempo_vida(
    score: float,
    volatilidade: str,
    quantidade_mudancas: int,
    odds_em_alerta: int,
) -> int:
    """
    Estima uma janela operacional em minutos.

    Esta estimativa é heurística e não representa
    o tempo real garantido da oportunidade.
    """

    minutos = 5.0

    minutos += (
        score / 100
    ) * 12

    if volatilidade == "BAIXA":
        minutos += 5

    elif volatilidade == "MEDIA":
        minutos += 2

    elif volatilidade == "ALTA":
        minutos -= 4

    minutos -= min(
        quantidade_mudancas * 0.4,
        5,
    )

    minutos -= min(
        odds_em_alerta * 2,
        6,
    )

    return max(
        1,
        round(minutos),
    )


def _estimar_probabilidade_sobrevivencia(
    score: float,
    volatilidade: str,
    odds_em_alerta: int,
    direcao_mercado: str,
) -> float:
    """
    Estima a probabilidade de permanência da surebet.

    O resultado é determinístico e baseado apenas
    nos indicadores disponíveis.
    """

    probabilidade = (
        35
        + score * 0.55
    )

    if volatilidade == "BAIXA":
        probabilidade += 8

    elif volatilidade == "MEDIA":
        probabilidade += 2

    elif volatilidade == "ALTA":
        probabilidade -= 12

    probabilidade -= min(
        odds_em_alerta * 5,
        20,
    )

    if direcao_mercado == "FORTALECENDO":
        probabilidade += 5

    elif direcao_mercado in {
        "ENFRAQUECENDO",
        "TENDENCIA_NEGATIVA",
    }:
        probabilidade -= 8

    return round(
        _limitar(
            probabilidade,
            5,
            98,
        ),
        1,
    )


def _estimar_probabilidade_melhora(
    tendencias_subindo: int,
    tendencias_caindo: int,
    total_odds: int,
    volatilidade: str,
    surebet_score: float,
) -> float:
    """
    Estima a chance de melhora da oportunidade.
    """

    if total_odds <= 0:
        return 0.0

    percentual_subindo = (
        tendencias_subindo
        / total_odds
    ) * 100

    percentual_caindo = (
        tendencias_caindo
        / total_odds
    ) * 100

    probabilidade = (
        percentual_subindo * 0.55
        + surebet_score * 0.30
        - percentual_caindo * 0.20
    )

    if volatilidade == "ALTA":
        probabilidade -= 8

    elif volatilidade == "BAIXA":
        probabilidade += 4

    return round(
        _limitar(
            probabilidade,
            0,
            95,
        ),
        1,
    )


def _gerar_motivos(
    *,
    lucro_percentual: float,
    opportunity_score: float,
    decision_score: float,
    surebet_score: float,
    tendencias_subindo: int,
    total_odds: int,
    volatilidade: str,
    odds_em_alerta: int,
) -> tuple[
    list[str],
    list[str],
]:
    """
    Gera motivos favoráveis e fatores de atenção.
    """

    positivos: list[str] = []
    riscos: list[str] = []

    if lucro_percentual >= 5:
        positivos.append(
            "Margem de lucro elevada.",
        )
    elif lucro_percentual < 2:
        riscos.append(
            "Margem de lucro reduzida.",
        )

    if opportunity_score >= 90:
        positivos.append(
            "Opportunity Score em nível excelente.",
        )
    elif opportunity_score < 55:
        riscos.append(
            "Opportunity Score abaixo do nível ideal.",
        )

    if decision_score >= 80:
        positivos.append(
            "Decision Engine apresenta alta confiança.",
        )
    elif decision_score < 55:
        riscos.append(
            "Decision Engine ainda apresenta baixa confiança.",
        )

    if surebet_score >= 75:
        positivos.append(
            "Surebet Intelligence indica forte consistência.",
        )
    elif surebet_score < 55:
        riscos.append(
            "Surebet Intelligence ainda apresenta baixa força.",
        )

    if (
        total_odds > 0
        and tendencias_subindo == total_odds
    ):
        positivos.append(
            "Todas as odds analisadas apresentam tendência positiva.",
        )
    elif tendencias_subindo == 0:
        riscos.append(
            "Nenhuma odd apresenta tendência positiva.",
        )

    if volatilidade == "BAIXA":
        positivos.append(
            "Baixa volatilidade identificada.",
        )

    elif volatilidade == "ALTA":
        riscos.append(
            "Alta volatilidade detectada.",
        )

    elif volatilidade == "SEM_DADOS":
        riscos.append(
            "Ainda não existem dados suficientes de volatilidade.",
        )

    if odds_em_alerta > 0:
        riscos.append(
            f"{odds_em_alerta} odd(s) está(ão) em alerta.",
        )

    if not positivos:
        positivos.append(
            "A oportunidade permanece sob análise.",
        )

    if not riscos:
        riscos.append(
            "Confirmar as odds e os limites antes da execução.",
        )

    return (
        positivos,
        riscos,
    )


def gerar_prediction_center(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Consolida os indicadores da surebet em uma
    estimativa operacional explicável.

    Este serviço não usa aprendizado de máquina.
    As probabilidades e o tempo estimado são
    heurísticos e não representam garantia.
    """

    opportunity_score = _normalizar_numero(
        surebet.get(
            "opportunity_score",
            0,
        ),
    )

    opportunity_intelligence_score = (
        _normalizar_numero(
            surebet.get(
                "opportunity_intelligence_score",
                0,
            ),
        )
    )

    surebet_intelligence_score = (
        _normalizar_numero(
            surebet.get(
                "surebet_intelligence_score",
                0,
            ),
        )
    )

    decision_score = _normalizar_numero(
        surebet.get(
            "decision_score",
            0,
        ),
    )

    ai_recommendation_score = (
        _normalizar_numero(
            surebet.get(
                "ai_recommendation_score",
                0,
            ),
        )
    )

    lucro_percentual = _normalizar_numero(
        surebet.get(
            "lucro_percentual",
            0,
        ),
    )

    volatilidade = _normalizar_texto(
        surebet.get(
            "volatilidade",
            "SEM_DADOS",
        ),
        "SEM_DADOS",
    ).upper()

    quantidade_mudancas = _normalizar_inteiro(
        surebet.get(
            "quantidade_mudancas",
            0,
        ),
    )

    decision_action = _normalizar_texto(
        surebet.get(
            "decision_action",
            "AGUARDAR",
        ),
        "AGUARDAR",
    ).upper()

    snapshot = _normalizar_lista(
        surebet.get(
            "snapshot",
            [],
        ),
    )

    total_odds = len(
        snapshot,
    )

    tendencias_subindo = 0
    tendencias_caindo = 0
    tendencias_estaveis = 0
    odds_em_alerta = 0
    confiancas_previsao: list[float] = []

    for aposta in snapshot:
        if not isinstance(
            aposta,
            dict,
        ):
            continue

        trend = (
            aposta.get(
                "trend",
                {},
            )
            if isinstance(
                aposta.get(
                    "trend",
                    {},
                ),
                dict,
            )
            else {}
        )

        direcao = _normalizar_texto(
            trend.get(
                "direcao",
                "INDEFINIDA",
            ),
            "INDEFINIDA",
        ).upper()

        if direcao == "SUBINDO":
            tendencias_subindo += 1

        elif direcao == "CAINDO":
            tendencias_caindo += 1

        else:
            tendencias_estaveis += 1

        trend_intelligence = (
            aposta.get(
                "trend_intelligence",
                {},
            )
            if isinstance(
                aposta.get(
                    "trend_intelligence",
                    {},
                ),
                dict,
            )
            else {}
        )

        if bool(
            trend_intelligence.get(
                "alerta",
                False,
            )
        ):
            odds_em_alerta += 1

        previsao = aposta.get(
            "previsao",
            {},
        )

        if isinstance(
            previsao,
            dict,
        ):
            confianca = _normalizar_numero(
                previsao.get(
                    "confianca_percentual",
                    0,
                ),
            )

            if confianca > 0:
                confiancas_previsao.append(
                    confianca,
                )

    direcao_mercado = _obter_direcao_mercado(
        tendencias_subindo=(
            tendencias_subindo
        ),
        tendencias_caindo=(
            tendencias_caindo
        ),
        total_odds=total_odds,
    )

    confianca_previsoes = (
        sum(
            confiancas_previsao,
        )
        / len(
            confiancas_previsao,
        )
        if confiancas_previsao
        else 0.0
    )

    score = (
        opportunity_score * 0.15
        + opportunity_intelligence_score * 0.15
        + surebet_intelligence_score * 0.20
        + decision_score * 0.25
        + ai_recommendation_score * 0.20
        + confianca_previsoes * 0.05
    )

    if lucro_percentual >= 5:
        score += 4

    if (
        total_odds > 0
        and tendencias_subindo == total_odds
    ):
        score += 4

    if volatilidade == "ALTA":
        score -= 10

    if odds_em_alerta > 0:
        score -= min(
            odds_em_alerta * 4,
            12,
        )

    if quantidade_mudancas > 8:
        score -= 5

    prediction_score = round(
        _limitar(
            score,
        ),
        1,
    )

    survival_probability = (
        _estimar_probabilidade_sobrevivencia(
            score=prediction_score,
            volatilidade=volatilidade,
            odds_em_alerta=(
                odds_em_alerta
            ),
            direcao_mercado=(
                direcao_mercado
            ),
        )
    )

    improvement_probability = (
        _estimar_probabilidade_melhora(
            tendencias_subindo=(
                tendencias_subindo
            ),
            tendencias_caindo=(
                tendencias_caindo
            ),
            total_odds=total_odds,
            volatilidade=volatilidade,
            surebet_score=(
                surebet_intelligence_score
            ),
        )
    )

    disappearance_probability = round(
        100
        - survival_probability,
        1,
    )

    estimated_lifetime_minutes = (
        _estimar_tempo_vida(
            score=prediction_score,
            volatilidade=volatilidade,
            quantidade_mudancas=(
                quantidade_mudancas
            ),
            odds_em_alerta=(
                odds_em_alerta
            ),
        )
    )

    recommended_action = (
        _obter_acao_recomendada(
            score=prediction_score,
            decisao_atual=decision_action,
            direcao_mercado=(
                direcao_mercado
            ),
            volatilidade=volatilidade,
        )
    )

    confidence = _classificar_confianca(
        prediction_score,
    )

    motivos_positivos, riscos = (
        _gerar_motivos(
            lucro_percentual=(
                lucro_percentual
            ),
            opportunity_score=(
                opportunity_score
            ),
            decision_score=(
                decision_score
            ),
            surebet_score=(
                surebet_intelligence_score
            ),
            tendencias_subindo=(
                tendencias_subindo
            ),
            total_odds=total_odds,
            volatilidade=volatilidade,
            odds_em_alerta=(
                odds_em_alerta
            ),
        )
    )

    if recommended_action == "EXECUTAR":
        reason = (
            "Os indicadores consolidados apresentam "
            "boa consistência operacional. Confirme "
            "as odds antes de executar."
        )

    elif recommended_action == "DESCARTAR":
        reason = (
            "Os indicadores atuais não justificam "
            "a execução da oportunidade."
        )

    elif recommended_action == "MONITORAR":
        reason = (
            "A oportunidade apresenta potencial, mas "
            "deve permanecer sob monitoramento."
        )

    else:
        reason = (
            "Os dados ainda não apresentam confiança "
            "suficiente para uma execução imediata."
        )

    return {
        "status": "OK",
        "prediction_score": (
            prediction_score
        ),
        "survival_probability": (
            survival_probability
        ),
        "disappearance_probability": (
            disappearance_probability
        ),
        "improvement_probability": (
            improvement_probability
        ),
        "estimated_lifetime_minutes": (
            estimated_lifetime_minutes
        ),
        "market_direction": (
            direcao_mercado
        ),
        "recommended_action": (
            recommended_action
        ),
        "confidence": confidence,
        "reason": reason,
        "motivos_positivos": (
            motivos_positivos
        ),
        "riscos": riscos,
        "indicadores": {
            "opportunity_score": (
                opportunity_score
            ),
            "opportunity_intelligence_score": (
                opportunity_intelligence_score
            ),
            "surebet_intelligence_score": (
                surebet_intelligence_score
            ),
            "decision_score": (
                decision_score
            ),
            "ai_recommendation_score": (
                ai_recommendation_score
            ),
            "confianca_previsoes_odds": round(
                confianca_previsoes,
                1,
            ),
            "lucro_percentual": (
                lucro_percentual
            ),
            "total_odds": total_odds,
            "tendencias_subindo": (
                tendencias_subindo
            ),
            "tendencias_caindo": (
                tendencias_caindo
            ),
            "tendencias_estaveis": (
                tendencias_estaveis
            ),
            "odds_em_alerta": (
                odds_em_alerta
            ),
            "volatilidade": volatilidade,
            "quantidade_mudancas": (
                quantidade_mudancas
            ),
        },
        "aviso": (
            "Estimativa heurística baseada nos dados "
            "disponíveis. Não representa garantia de "
            "tempo, permanência, lucro ou resultado."
        ),
    }