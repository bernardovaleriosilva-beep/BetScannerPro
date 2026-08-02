from collections import Counter
from statistics import mean
from typing import Any


def calcular_opportunity_score(
    lucro_percentual: float,
) -> int:
    """
    Calcula o score principal da oportunidade
    com base no lucro percentual.
    """

    lucro = float(lucro_percentual or 0)

    if lucro < 1:
        return 20

    if lucro < 2:
        return 40

    if lucro < 4:
        return 60

    if lucro < 6:
        return 80

    return 100


def classificar_confianca(
    score: int,
) -> dict[str, str]:
    """
    Classifica a confiança da oportunidade.
    """

    if score >= 90:
        return {
            "titulo": "Muito alta",
            "cor": "success",
            "descricao": (
                "Oportunidade com excelente pontuação "
                "e forte relação entre lucro e retorno."
            ),
        }

    if score >= 70:
        return {
            "titulo": "Alta",
            "cor": "info",
            "descricao": (
                "Oportunidade com indicadores favoráveis "
                "e boa pontuação."
            ),
        }

    if score >= 50:
        return {
            "titulo": "Moderada",
            "cor": "warning",
            "descricao": (
                "Oportunidade válida, mas sujeita a maior "
                "variação das odds."
            ),
        }

    return {
        "titulo": "Baixa",
        "cor": "danger",
        "descricao": (
            "Oportunidade com pontuação reduzida e maior "
            "necessidade de confirmação."
        ),
    }


def classificar_risco(
    score: int,
    lucro_percentual: float,
    quantidade_casas: int,
) -> dict[str, str]:
    """
    Avalia o risco operacional da oportunidade.
    """

    lucro = float(lucro_percentual or 0)

    if (
        score >= 85
        and lucro >= 2
        and quantidade_casas >= 2
    ):
        return {
            "titulo": "Baixo",
            "cor": "success",
            "descricao": (
                "Boa pontuação, margem relevante e "
                "distribuição entre múltiplas casas."
            ),
        }

    if score >= 60 and quantidade_casas >= 2:
        return {
            "titulo": "Moderado",
            "cor": "warning",
            "descricao": (
                "A oportunidade é interessante, mas as "
                "odds devem ser confirmadas antes da entrada."
            ),
        }

    return {
        "titulo": "Elevado",
        "cor": "danger",
        "descricao": (
            "Recomenda-se revisar disponibilidade, limites "
            "e atualização das odds."
        ),
    }


def gerar_recomendacao(
    score: int,
    lucro_percentual: float,
) -> dict[str, str]:
    """
    Gera uma recomendação operacional determinística.
    """

    lucro = float(lucro_percentual or 0)

    if score >= 90 and lucro >= 3:
        return {
            "titulo": "Prioridade alta",
            "cor": "success",
            "descricao": (
                "Score elevado e margem de lucro relevante. "
                "Confirme as odds antes de executar."
            ),
        }

    if score >= 70:
        return {
            "titulo": "Analisar agora",
            "cor": "info",
            "descricao": (
                "A oportunidade apresenta bons indicadores, "
                "mas requer confirmação das odds."
            ),
        }

    if score >= 50:
        return {
            "titulo": "Acompanhar",
            "cor": "warning",
            "descricao": (
                "Mantenha a oportunidade sob observação "
                "antes de decidir."
            ),
        }

    return {
        "titulo": "Revisar com cautela",
        "cor": "danger",
        "descricao": (
            "Os indicadores atuais não justificam "
            "prioridade elevada."
        ),
    }


def obter_casas_snapshot(
    snapshot: Any,
) -> list[str]:
    """
    Extrai as casas únicas existentes no snapshot.
    """

    if not isinstance(snapshot, list):
        return []

    casas = {
        item.get("casa")
        for item in snapshot
        if isinstance(item, dict)
        and item.get("casa")
    }

    return sorted(casas)


def enriquecer_surebet(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Acrescenta inteligência à surebet sem alterar
    os dados originais.
    """

    lucro_percentual = float(
        surebet.get(
            "lucro_percentual",
            0,
        )
        or 0
    )

    score = calcular_opportunity_score(
        lucro_percentual,
    )

    estrelas = max(
        1,
        min(
            5,
            round(score / 20),
        ),
    )

    casas = obter_casas_snapshot(
        surebet.get("snapshot"),
    )

    confianca = classificar_confianca(
        score,
    )

    risco = classificar_risco(
        score=score,
        lucro_percentual=lucro_percentual,
        quantidade_casas=len(casas),
    )

    recomendacao = gerar_recomendacao(
        score=score,
        lucro_percentual=lucro_percentual,
    )

    classificacao = {
        "titulo": confianca["titulo"],
        "estrelas": estrelas,
        "cor": confianca["cor"],
        "descricao": confianca["descricao"],
    }

    alertas: list[str] = []

    if lucro_percentual >= 5:
        alertas.append(
            "Lucro superior a 5%",
        )

    if score >= 90:
        alertas.append(
            "Opportunity Score acima de 90",
        )

    if surebet.get("mercado") == "h2h":
        alertas.append(
            "Mercado H2H",
        )

    if len(casas) < 2:
        alertas.append(
            "Poucas casas na composição",
        )

    return {
        **surebet,
        "opportunity_score": score,
        "estrelas": estrelas,
        "classificacao": classificacao,
        "confianca": confianca,
        "risco": risco,
        "recomendacao": recomendacao,
        "casas_utilizadas": casas,
        "alertas": alertas,
    }


def gerar_resumo_inteligente(
    surebets: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Gera indicadores consolidados para o dashboard.
    """

    if not surebets:
        return {
            "summary": {
                "lucro_medio": 0.0,
                "total_surebets": 0,
                "melhor_casa": None,
                "mercado_principal": None,
                "score_medio": 0,
            },
            "scanner_status": "Sem oportunidades",
            "insights": [
                "Nenhuma surebet ativa no momento.",
            ],
        }

    surebets_enriquecidas = [
        enriquecer_surebet(surebet)
        for surebet in surebets
    ]

    lucros = [
        float(
            surebet.get(
                "lucro_percentual",
                0,
            )
            or 0
        )
        for surebet in surebets_enriquecidas
    ]

    scores = [
        int(
            surebet.get(
                "opportunity_score",
                0,
            )
            or 0
        )
        for surebet in surebets_enriquecidas
    ]

    mercados = Counter(
        str(
            surebet.get(
                "mercado",
                "Desconhecido",
            )
        )
        for surebet in surebets_enriquecidas
    )

    casas = Counter()

    for surebet in surebets_enriquecidas:
        casas.update(
            surebet.get(
                "casas_utilizadas",
                [],
            )
        )

    lucro_medio = round(
        mean(lucros),
        2,
    )

    score_medio = round(
        mean(scores),
    )

    melhor_casa = None

    if casas:
        nome_casa, quantidade = (
            casas.most_common(1)[0]
        )

        melhor_casa = {
            "casa": nome_casa,
            "quantidade": quantidade,
        }

    mercado_principal = None

    if mercados:
        mercado, quantidade = (
            mercados.most_common(1)[0]
        )

        mercado_principal = {
            "mercado": mercado,
            "quantidade": quantidade,
        }

    insights: list[str] = []

    if lucro_medio >= 5:
        insights.append(
            "A média de lucro das oportunidades está excelente.",
        )
    elif lucro_medio >= 2:
        insights.append(
            "A média de lucro das oportunidades está favorável.",
        )

    if score_medio >= 90:
        insights.append(
            "O Opportunity Score médio está em nível muito alto.",
        )
    elif score_medio >= 70:
        insights.append(
            "O Opportunity Score médio está em bom nível.",
        )

    if len(surebets_enriquecidas) >= 10:
        insights.append(
            "Há uma grande quantidade de oportunidades disponíveis.",
        )

    if mercado_principal:
        insights.append(
            "O mercado mais frequente é "
            f"{mercado_principal['mercado']}.",
        )

    if melhor_casa:
        insights.append(
            "A casa mais presente nas oportunidades é "
            f"{melhor_casa['casa']}.",
        )

    if not insights:
        insights.append(
            "O scanner está operando normalmente, mas ainda há poucos dados para análises avançadas.",
        )

    if score_medio >= 90:
        scanner_status = "Excelente"
    elif score_medio >= 70:
        scanner_status = "Bom"
    elif score_medio >= 50:
        scanner_status = "Regular"
    else:
        scanner_status = "Atenção"

    return {
        "summary": {
            "lucro_medio": lucro_medio,
            "total_surebets": len(
                surebets_enriquecidas,
            ),
            "melhor_casa": melhor_casa,
            "mercado_principal": (
                mercado_principal
            ),
            "score_medio": score_medio,
        },
        "scanner_status": scanner_status,
        "insights": insights,
    }