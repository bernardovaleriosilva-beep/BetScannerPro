from __future__ import annotations

import math
from typing import Any


OPPORTUNITY_ENGINE_VERSION = "2.0.0"

CLASSIFICACAO_PREMIUM = "PREMIUM"
CLASSIFICACAO_EXCELENTE = "EXCELENTE"
CLASSIFICACAO_BOA = "BOA"
CLASSIFICACAO_MODERADA = "MODERADA"
CLASSIFICACAO_ARRISCADA = "ARRISCADA"

STATUS_OK = "OK"
STATUS_DADOS_INSUFICIENTES = "DADOS_INSUFICIENTES"


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float finito.
    """

    try:
        numero = float(valor)

        if not math.isfinite(numero):
            return padrao

        return numero
    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
    """
    Converte um valor em inteiro não negativo.
    """

    try:
        numero = int(
            float(valor),
        )
    except (
        TypeError,
        ValueError,
    ):
        return padrao

    return max(
        0,
        numero,
    )


def _normalizar_texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    """
    Normaliza campos textuais.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    """
    Retorna apenas listas válidas.
    """

    return (
        valor
        if isinstance(
            valor,
            list,
        )
        else []
    )


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    """
    Retorna apenas dicionários válidos.
    """

    return (
        valor
        if isinstance(
            valor,
            dict,
        )
        else {}
    )


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um número dentro de um intervalo.
    """

    return max(
        minimo,
        min(
            maximo,
            valor,
        ),
    )


def _arredondar(
    valor: Any,
    casas: int = 2,
) -> float:
    """
    Normaliza e arredonda um valor numérico.
    """

    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _extrair_snapshot(
    surebet: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extrai somente apostas válidas do snapshot.
    """

    return [
        item
        for item in _normalizar_lista(
            surebet.get(
                "snapshot",
            )
        )
        if isinstance(
            item,
            dict,
        )
    ]


def _extrair_casas(
    surebet: dict[str, Any],
) -> list[str]:
    """
    Extrai as casas únicas da oportunidade.
    """

    casas: set[str] = set()

    casas_existentes = _normalizar_lista(
        surebet.get(
            "casas_utilizadas",
        )
    )

    for casa in casas_existentes:
        nome = _normalizar_texto(
            casa,
            "",
        )

        if nome:
            casas.add(
                nome,
            )

    for aposta in _extrair_snapshot(
        surebet,
    ):
        nome = _normalizar_texto(
            aposta.get(
                "casa",
                aposta.get(
                    "bookmaker",
                    aposta.get(
                        "bookmaker_nome",
                    ),
                ),
            ),
            "",
        )

        if nome:
            casas.add(
                nome,
            )

    return sorted(
        casas,
    )


def _obter_quantidade_casas(
    surebet: dict[str, Any],
) -> int:
    """
    Obtém a quantidade de casas participantes.
    """

    casas = _extrair_casas(
        surebet,
    )

    if casas:
        return len(
            casas,
        )

    quantidade = _normalizar_inteiro(
        surebet.get(
            "quantidade_casas",
        )
    )

    if quantidade > 0:
        return quantidade

    return len(
        _extrair_snapshot(
            surebet,
        )
    )


def _obter_investimento_total(
    surebet: dict[str, Any],
) -> float:
    """
    Obtém o valor total investido.
    """

    return max(
        0.0,
        _normalizar_numero(
            surebet.get(
                "investimento_total",
            )
        ),
    )


def _obter_retorno_garantido(
    surebet: dict[str, Any],
) -> float:
    """
    Obtém o retorno garantido da oportunidade.
    """

    return max(
        0.0,
        _normalizar_numero(
            surebet.get(
                "retorno_garantido",
            )
        ),
    )


def _obter_lucro_estimado(
    surebet: dict[str, Any],
) -> float:
    """
    Obtém ou calcula o lucro estimado.
    """

    lucro_informado = surebet.get(
        "lucro_estimado",
    )

    if lucro_informado is not None:
        return _normalizar_numero(
            lucro_informado,
        )

    investimento = _obter_investimento_total(
        surebet,
    )

    retorno = _obter_retorno_garantido(
        surebet,
    )

    return retorno - investimento


def _obter_lucro_percentual(
    surebet: dict[str, Any],
) -> float:
    """
    Obtém ou calcula o lucro percentual.
    """

    lucro_informado = surebet.get(
        "lucro_percentual",
    )

    if lucro_informado is not None:
        return _normalizar_numero(
            lucro_informado,
        )

    investimento = _obter_investimento_total(
        surebet,
    )

    lucro_estimado = _obter_lucro_estimado(
        surebet,
    )

    if investimento <= 0:
        return 0.0

    return (
        lucro_estimado
        / investimento
    ) * 100


def _obter_roi(
    surebet: dict[str, Any],
) -> float:
    """
    Calcula o ROI percentual da oportunidade.
    """

    investimento = _obter_investimento_total(
        surebet,
    )

    lucro_estimado = _obter_lucro_estimado(
        surebet,
    )

    if investimento <= 0:
        return _obter_lucro_percentual(
            surebet,
        )

    return (
        lucro_estimado
        / investimento
    ) * 100


def _obter_soma_probabilidades(
    surebet: dict[str, Any],
) -> float:
    """
    Obtém a soma das probabilidades implícitas.
    """

    return max(
        0.0,
        _normalizar_numero(
            surebet.get(
                "soma_probabilidades",
            )
        ),
    )


def _obter_margem_surebet(
    surebet: dict[str, Any],
) -> float:
    """
    Calcula a margem matemática da surebet.

    Uma soma de probabilidades igual a 0.95 gera
    margem aproximada de 5%.
    """

    soma = _obter_soma_probabilidades(
        surebet,
    )

    if soma <= 0:
        return max(
            0.0,
            _obter_lucro_percentual(
                surebet,
            ),
        )

    return max(
        0.0,
        (
            1.0 - soma
        )
        * 100,
    )


def _calcular_score_lucro(
    lucro_percentual: float,
) -> float:
    """
    Calcula o componente relacionado ao lucro.

    Peso máximo: 35 pontos.
    """

    if lucro_percentual <= 0:
        return 0.0

    if lucro_percentual >= 10:
        return 35.0

    return _limitar(
        lucro_percentual
        / 10
        * 35,
        0,
        35,
    )


def _calcular_score_roi(
    roi_percentual: float,
) -> float:
    """
    Calcula o componente relacionado ao ROI.

    Peso máximo: 20 pontos.
    """

    if roi_percentual <= 0:
        return 0.0

    if roi_percentual >= 10:
        return 20.0

    return _limitar(
        roi_percentual
        / 10
        * 20,
        0,
        20,
    )


def _calcular_score_margem(
    margem_percentual: float,
) -> float:
    """
    Calcula o componente da margem matemática.

    Peso máximo: 20 pontos.
    """

    if margem_percentual <= 0:
        return 0.0

    if margem_percentual >= 8:
        return 20.0

    return _limitar(
        margem_percentual
        / 8
        * 20,
        0,
        20,
    )


def _calcular_score_casas(
    quantidade_casas: int,
) -> float:
    """
    Calcula o componente da diversidade de casas.

    Peso máximo: 15 pontos.
    """

    if quantidade_casas <= 1:
        return 0.0

    if quantidade_casas == 2:
        return 7.0

    if quantidade_casas == 3:
        return 10.0

    if quantidade_casas == 4:
        return 12.5

    return 15.0


def _calcular_score_soma_probabilidades(
    soma_probabilidades: float,
) -> float:
    """
    Avalia a qualidade da soma das probabilidades.

    Peso máximo: 10 pontos.
    """

    if soma_probabilidades <= 0:
        return 0.0

    if soma_probabilidades < 0.90:
        return 10.0

    if soma_probabilidades < 0.94:
        return 9.0

    if soma_probabilidades < 0.97:
        return 7.5

    if soma_probabilidades < 1.0:
        return 5.0

    return 0.0


def _classificar_oportunidade(
    score: float,
) -> str:
    """
    Classifica a oportunidade pelo score final.
    """

    if score >= 90:
        return CLASSIFICACAO_PREMIUM

    if score >= 80:
        return CLASSIFICACAO_EXCELENTE

    if score >= 65:
        return CLASSIFICACAO_BOA

    if score >= 45:
        return CLASSIFICACAO_MODERADA

    return CLASSIFICACAO_ARRISCADA


def _obter_nivel_confianca(
    score: float,
) -> str:
    """
    Classifica a confiança do Opportunity Engine.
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


def _gerar_pontos_positivos(
    *,
    lucro_percentual: float,
    roi_percentual: float,
    margem_percentual: float,
    quantidade_casas: int,
    soma_probabilidades: float,
) -> list[str]:
    """
    Gera justificativas positivas da oportunidade.
    """

    motivos: list[str] = []

    if lucro_percentual >= 8:
        motivos.append(
            "Lucro percentual em nível muito elevado."
        )
    elif lucro_percentual >= 5:
        motivos.append(
            "Lucro percentual em nível elevado."
        )
    elif lucro_percentual >= 2:
        motivos.append(
            "Lucro percentual positivo e relevante."
        )

    if roi_percentual >= 5:
        motivos.append(
            "Retorno sobre o investimento favorável."
        )

    if margem_percentual >= 5:
        motivos.append(
            "Margem matemática da surebet elevada."
        )
    elif margem_percentual > 0:
        motivos.append(
            "A soma das probabilidades confirma "
            "uma margem matemática positiva."
        )

    if quantidade_casas >= 4:
        motivos.append(
            "Boa diversidade de casas participantes."
        )
    elif quantidade_casas >= 2:
        motivos.append(
            "A oportunidade utiliza mais de uma casa."
        )

    if (
        soma_probabilidades > 0
        and soma_probabilidades <= 0.95
    ):
        motivos.append(
            "Soma das probabilidades em faixa "
            "muito favorável."
        )

    return motivos


def _gerar_pontos_atencao(
    *,
    lucro_percentual: float,
    roi_percentual: float,
    margem_percentual: float,
    quantidade_casas: int,
    soma_probabilidades: float,
    investimento_total: float,
    snapshot: list[dict[str, Any]],
) -> list[str]:
    """
    Gera fatores que exigem atenção.
    """

    alertas: list[str] = []

    if lucro_percentual <= 0:
        alertas.append(
            "O lucro percentual não é positivo."
        )
    elif lucro_percentual < 1:
        alertas.append(
            "A margem de lucro é muito pequena."
        )

    if roi_percentual < 1:
        alertas.append(
            "O retorno sobre o investimento está baixo."
        )

    if margem_percentual <= 0:
        alertas.append(
            "Não foi identificada margem matemática "
            "positiva."
        )

    if quantidade_casas < 2:
        alertas.append(
            "Quantidade insuficiente de casas "
            "para uma surebet convencional."
        )

    if soma_probabilidades >= 1:
        alertas.append(
            "A soma das probabilidades é igual ou "
            "superior a 1."
        )

    if investimento_total <= 0:
        alertas.append(
            "O investimento total não foi informado "
            "ou é inválido."
        )

    if not snapshot:
        alertas.append(
            "O snapshot das apostas está vazio."
        )

    return alertas


def _gerar_resumo(
    *,
    classificacao: str,
    score: float,
    lucro_percentual: float,
    quantidade_casas: int,
) -> str:
    """
    Gera um resumo legível da análise.
    """

    if classificacao == CLASSIFICACAO_PREMIUM:
        return (
            "Oportunidade premium, com combinação "
            "muito favorável entre lucro, margem e "
            "diversidade de casas."
        )

    if classificacao == CLASSIFICACAO_EXCELENTE:
        return (
            "Oportunidade excelente, com indicadores "
            "financeiros e matemáticos consistentes."
        )

    if classificacao == CLASSIFICACAO_BOA:
        return (
            "Boa oportunidade, embora alguns fatores "
            "ainda possam melhorar."
        )

    if classificacao == CLASSIFICACAO_MODERADA:
        return (
            "Oportunidade moderada. Recomenda-se "
            "avaliar os demais motores antes de agir."
        )

    return (
        "Oportunidade arriscada ou com dados "
        "insuficientes para uma avaliação favorável. "
        f"Score atual: {score:.2f}; lucro: "
        f"{lucro_percentual:.2f}%; casas: "
        f"{quantidade_casas}."
    )


def _obter_status(
    *,
    snapshot: list[dict[str, Any]],
    quantidade_casas: int,
    soma_probabilidades: float,
    lucro_percentual: float,
) -> str:
    """
    Define se existem dados mínimos para análise.
    """

    possui_dado_financeiro = (
        lucro_percentual != 0
        or soma_probabilidades > 0
    )

    possui_estrutura = (
        bool(snapshot)
        or quantidade_casas > 0
    )

    if (
        possui_dado_financeiro
        and possui_estrutura
    ):
        return STATUS_OK

    return STATUS_DADOS_INSUFICIENTES


def analisar_oportunidade(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Executa o Opportunity Engine.

    A análise utiliza somente dados presentes na
    surebet recebida. Não consulta banco, APIs ou
    outros motores.

    Retorna um objeto padronizado com score,
    classificação, componentes e justificativas.
    """

    if not isinstance(
        surebet,
        dict,
    ):
        raise TypeError(
            "A surebet deve ser um dicionário.",
        )

    snapshot = _extrair_snapshot(
        surebet,
    )

    casas = _extrair_casas(
        surebet,
    )

    quantidade_casas = (
        len(casas)
        if casas
        else _obter_quantidade_casas(
            surebet,
        )
    )

    investimento_total = (
        _obter_investimento_total(
            surebet,
        )
    )

    retorno_garantido = (
        _obter_retorno_garantido(
            surebet,
        )
    )

    lucro_estimado = (
        _obter_lucro_estimado(
            surebet,
        )
    )

    lucro_percentual = (
        _obter_lucro_percentual(
            surebet,
        )
    )

    roi_percentual = _obter_roi(
        surebet,
    )

    soma_probabilidades = (
        _obter_soma_probabilidades(
            surebet,
        )
    )

    margem_percentual = (
        _obter_margem_surebet(
            surebet,
        )
    )

    score_lucro = _calcular_score_lucro(
        lucro_percentual,
    )

    score_roi = _calcular_score_roi(
        roi_percentual,
    )

    score_margem = _calcular_score_margem(
        margem_percentual,
    )

    score_casas = _calcular_score_casas(
        quantidade_casas,
    )

    score_probabilidades = (
        _calcular_score_soma_probabilidades(
            soma_probabilidades,
        )
    )

    score_final = _limitar(
        score_lucro
        + score_roi
        + score_margem
        + score_casas
        + score_probabilidades,
    )

    classificacao = (
        _classificar_oportunidade(
            score_final,
        )
    )

    confianca = _obter_nivel_confianca(
        score_final,
    )

    pontos_positivos = (
        _gerar_pontos_positivos(
            lucro_percentual=(
                lucro_percentual
            ),
            roi_percentual=(
                roi_percentual
            ),
            margem_percentual=(
                margem_percentual
            ),
            quantidade_casas=(
                quantidade_casas
            ),
            soma_probabilidades=(
                soma_probabilidades
            ),
        )
    )

    pontos_atencao = (
        _gerar_pontos_atencao(
            lucro_percentual=(
                lucro_percentual
            ),
            roi_percentual=(
                roi_percentual
            ),
            margem_percentual=(
                margem_percentual
            ),
            quantidade_casas=(
                quantidade_casas
            ),
            soma_probabilidades=(
                soma_probabilidades
            ),
            investimento_total=(
                investimento_total
            ),
            snapshot=snapshot,
        )
    )

    status = _obter_status(
        snapshot=snapshot,
        quantidade_casas=(
            quantidade_casas
        ),
        soma_probabilidades=(
            soma_probabilidades
        ),
        lucro_percentual=(
            lucro_percentual
        ),
    )

    resumo = _gerar_resumo(
        classificacao=classificacao,
        score=score_final,
        lucro_percentual=(
            lucro_percentual
        ),
        quantidade_casas=(
            quantidade_casas
        ),
    )

    return {
        "engine": "OPPORTUNITY_ENGINE",
        "engine_version": (
            OPPORTUNITY_ENGINE_VERSION
        ),
        "status": status,
        "score": _arredondar(
            score_final,
        ),
        "classification": classificacao,
        "confidence": confianca,
        "summary": resumo,
        "metrics": {
            "lucro_percentual": (
                _arredondar(
                    lucro_percentual,
                    4,
                )
            ),
            "roi_percentual": (
                _arredondar(
                    roi_percentual,
                    4,
                )
            ),
            "margem_percentual": (
                _arredondar(
                    margem_percentual,
                    4,
                )
            ),
            "investimento_total": (
                _arredondar(
                    investimento_total,
                    2,
                )
            ),
            "retorno_garantido": (
                _arredondar(
                    retorno_garantido,
                    2,
                )
            ),
            "lucro_estimado": (
                _arredondar(
                    lucro_estimado,
                    2,
                )
            ),
            "soma_probabilidades": (
                _arredondar(
                    soma_probabilidades,
                    6,
                )
            ),
            "quantidade_casas": (
                quantidade_casas
            ),
            "quantidade_apostas": len(
                snapshot,
            ),
        },
        "components": {
            "lucro": {
                "score": _arredondar(
                    score_lucro,
                ),
                "peso_maximo": 35.0,
            },
            "roi": {
                "score": _arredondar(
                    score_roi,
                ),
                "peso_maximo": 20.0,
            },
            "margem": {
                "score": _arredondar(
                    score_margem,
                ),
                "peso_maximo": 20.0,
            },
            "casas": {
                "score": _arredondar(
                    score_casas,
                ),
                "peso_maximo": 15.0,
            },
            "probabilidades": {
                "score": _arredondar(
                    score_probabilidades,
                ),
                "peso_maximo": 10.0,
            },
        },
        "positive_factors": (
            pontos_positivos
        ),
        "attention_factors": (
            pontos_atencao
        ),
        "bookmakers": casas,
        "metadata": {
            "surebet_id": surebet.get(
                "id",
                surebet.get(
                    "surebet_id",
                ),
            ),
            "jogo_id": surebet.get(
                "jogo_id",
            ),
            "mercado": _normalizar_texto(
                surebet.get(
                    "mercado",
                ),
            ),
        },
        "disclaimer": (
            "O Opportunity Score é uma avaliação "
            "heurística da qualidade financeira e "
            "matemática da oportunidade. Ele não "
            "garante lucro, permanência das odds ou "
            "aceitação das apostas pelas casas."
        ),
    }


def executar_opportunity_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Nome público alternativo para facilitar o uso
    pelo futuro Orchestrator.
    """

    return analisar_oportunidade(
        surebet,
    )


def obter_opportunity_score(
    surebet: dict[str, Any],
) -> float:
    """
    Retorna somente o score numérico.
    """

    resultado = analisar_oportunidade(
        surebet,
    )

    return _normalizar_numero(
        resultado.get(
            "score",
        )
    )


def enriquecer_com_opportunity_engine(
    surebet: dict[str, Any],
) -> dict[str, Any]:
    """
    Adiciona o resultado do motor sem remover os
    campos existentes da surebet.
    """

    resultado = analisar_oportunidade(
        surebet,
    )

    return {
        **surebet,
        "opportunity_engine": resultado,
        "opportunity_engine_score": (
            resultado["score"]
        ),
        "opportunity_engine_classification": (
            resultado["classification"]
        ),
        "opportunity_engine_confidence": (
            resultado["confidence"]
        ),
    }