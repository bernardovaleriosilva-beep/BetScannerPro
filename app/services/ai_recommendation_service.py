from typing import Any


def normalizar_numero(
    valor: Any,
) -> float:
    """
    Converte um valor para float com segurança.
    """

    try:
        return float(valor or 0)
    except (
        TypeError,
        ValueError,
    ):
        return 0.0


def limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro do intervalo definido.
    """

    return max(
        minimo,
        min(maximo, valor),
    )


def gerar_recomendacao_ia(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Gera uma recomendação explicável para uma surebet.

    Esta análise é determinística e usa apenas
    os indicadores já calculados pelo sistema.
    """

    opportunity_score = normalizar_numero(
        surebet.get(
            "opportunity_score",
            0,
        )
    )

    opportunity_intelligence = normalizar_numero(
        surebet.get(
            "opportunity_intelligence_score",
            0,
        )
    )

    surebet_intelligence = normalizar_numero(
        surebet.get(
            "surebet_intelligence_score",
            0,
        )
    )

    decision_score = normalizar_numero(
        surebet.get(
            "decision_score",
            0,
        )
    )

    lucro_percentual = normalizar_numero(
        surebet.get(
            "lucro_percentual",
            0,
        )
    )

    odds_analisadas = int(
        normalizar_numero(
            surebet.get(
                "odds_analisadas",
                0,
            )
        )
    )

    tendencias_subindo = int(
        normalizar_numero(
            surebet.get(
                "surebet_intelligence",
                {},
            ).get(
                "tendencias_subindo",
                0,
            )
        )
    )

    odds_em_alerta = int(
        normalizar_numero(
            surebet.get(
                "surebet_intelligence",
                {},
            ).get(
                "odds_em_alerta",
                0,
            )
        )
    )

    volatilidade = str(
        surebet.get(
            "volatilidade",
            "SEM_DADOS",
        )
        or "SEM_DADOS"
    ).upper()

    casas_utilizadas = (
        surebet.get(
            "casas_utilizadas",
            [],
        )
        if isinstance(
            surebet.get(
                "casas_utilizadas",
                [],
            ),
            list,
        )
        else []
    )

    decision_action = str(
        surebet.get(
            "decision_action",
            surebet.get(
                "decision",
                {},
            ).get(
                "acao",
                "AGUARDAR",
            ),
        )
        or "AGUARDAR"
    ).upper()

    motivos_positivos: list[str] = []
    riscos: list[str] = []

    if lucro_percentual >= 8:
        motivos_positivos.append(
            "Lucro percentual elevado."
        )
    elif lucro_percentual >= 5:
        motivos_positivos.append(
            "Lucro percentual acima da média."
        )
    elif lucro_percentual < 2:
        riscos.append(
            "Margem de lucro reduzida."
        )

    if opportunity_score >= 90:
        motivos_positivos.append(
            "Opportunity Score em nível excelente."
        )
    elif opportunity_score < 50:
        riscos.append(
            "Opportunity Score abaixo do ideal."
        )

    if opportunity_intelligence >= 75:
        motivos_positivos.append(
            "Opportunity Intelligence indica alta prioridade."
        )
    elif opportunity_intelligence < 55:
        riscos.append(
            "Opportunity Intelligence ainda é moderada."
        )

    if surebet_intelligence >= 75:
        motivos_positivos.append(
            "A análise consolidada das odds é forte."
        )
    elif surebet_intelligence < 55:
        riscos.append(
            "A inteligência consolidada da surebet ainda é baixa."
        )

    if (
        odds_analisadas > 0
        and tendencias_subindo == odds_analisadas
    ):
        motivos_positivos.append(
            "Todas as odds analisadas apresentam tendência positiva."
        )
    elif tendencias_subindo == 0:
        riscos.append(
            "Nenhuma odd apresenta tendência positiva."
        )

    if volatilidade == "BAIXA":
        motivos_positivos.append(
            "Baixa volatilidade identificada."
        )
    elif volatilidade == "ALTA":
        riscos.append(
            "Alta volatilidade detectada."
        )
    elif volatilidade == "SEM_DADOS":
        riscos.append(
            "Ainda não há dados suficientes de volatilidade."
        )

    if len(casas_utilizadas) >= 2:
        motivos_positivos.append(
            "A oportunidade utiliza múltiplas casas."
        )
    else:
        riscos.append(
            "Poucas casas participam da composição."
        )

    if odds_em_alerta > 0:
        riscos.append(
            f"{odds_em_alerta} odd(s) está(ão) em estado de alerta."
        )

    score = (
        opportunity_score * 0.20
        + opportunity_intelligence * 0.20
        + surebet_intelligence * 0.25
        + decision_score * 0.35
    )

    if lucro_percentual >= 5:
        score += 4

    if (
        odds_analisadas > 0
        and tendencias_subindo == odds_analisadas
    ):
        score += 4

    if volatilidade == "ALTA":
        score -= 8

    if odds_em_alerta > 0:
        score -= min(
            odds_em_alerta * 3,
            12,
        )

    score = round(
        limitar(score),
        1,
    )

    if score >= 90:
        nivel = "MUITO_ALTO"
    elif score >= 75:
        nivel = "ALTO"
    elif score >= 55:
        nivel = "MODERADO"
    else:
        nivel = "BAIXO"

    if decision_action == "EXECUTAR":
        recomendacao = "EXECUTAR"
    elif decision_action == "DESCARTAR":
        recomendacao = "DESCARTAR"
    else:
        recomendacao = "AGUARDAR"

    if recomendacao == "EXECUTAR":
        if score >= 85:
            conclusao = (
                "A oportunidade apresenta indicadores fortes. "
                "Confirme as odds e os limites antes da execução."
            )
        else:
            conclusao = (
                "A oportunidade pode ser executada, mas exige "
                "confirmação imediata das condições."
            )
    elif recomendacao == "DESCARTAR":
        conclusao = (
            "Os indicadores atuais não justificam a execução "
            "desta oportunidade."
        )
    else:
        conclusao = (
            "A oportunidade deve permanecer em observação até "
            "que os indicadores apresentem maior consistência."
        )

    if not riscos:
        riscos.append(
            "Confirmar disponibilidade e valores antes da execução."
        )

    return {
        "score": score,
        "recomendacao": recomendacao,
        "nivel": nivel,
        "conclusao": conclusao,
        "motivos_positivos": motivos_positivos,
        "riscos": riscos,
        "indicadores": {
            "opportunity_score": opportunity_score,
            "opportunity_intelligence_score": (
                opportunity_intelligence
            ),
            "surebet_intelligence_score": (
                surebet_intelligence
            ),
            "decision_score": decision_score,
            "lucro_percentual": lucro_percentual,
            "odds_analisadas": odds_analisadas,
            "tendencias_subindo": tendencias_subindo,
            "odds_em_alerta": odds_em_alerta,
            "volatilidade": volatilidade,
        },
        "aviso": (
            "Análise automática baseada nos dados disponíveis. "
            "Não representa garantia de resultado."
        ),
    }