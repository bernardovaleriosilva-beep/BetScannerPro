from __future__ import annotations

import math
from typing import Any, Iterable


NEAR_RULES_VERSION = "1.0.0"

CLASSIFICATION_SUREBET = "SUREBET"
CLASSIFICATION_QUASE_PRONTA = "QUASE_PRONTA"
CLASSIFICATION_MUITO_PROXIMA = "MUITO_PROXIMA"
CLASSIFICATION_PROXIMA = "PROXIMA"
CLASSIFICATION_OBSERVAR = "OBSERVAR"
CLASSIFICATION_IGNORAR = "IGNORAR"
CLASSIFICATION_DADOS_INSUFICIENTES = (
    "DADOS_INSUFICIENTES"
)

PRIORITY_CRITICA = "CRITICA"
PRIORITY_URGENTE = "URGENTE"
PRIORITY_ALTA = "ALTA"
PRIORITY_NORMAL = "NORMAL"
PRIORITY_BAIXA = "BAIXA"
PRIORITY_SEM_DADOS = "SEM_DADOS"


def normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor para float finito.
    """

    try:
        numero = float(
            valor,
        )

        if not math.isfinite(
            numero,
        ):
            return padrao

        return numero

    except (
        TypeError,
        ValueError,
    ):
        return padrao


def normalizar_inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
    """
    Converte um valor para inteiro.
    """

    try:
        return int(
            float(
                valor,
            )
        )

    except (
        TypeError,
        ValueError,
    ):
        return padrao


def limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro do intervalo definido.
    """

    numero = normalizar_numero(
        valor,
    )

    return max(
        minimo,
        min(
            maximo,
            numero,
        ),
    )


def arredondar(
    valor: Any,
    casas: int = 4,
) -> float:
    """
    Normaliza e arredonda um número.
    """

    return round(
        normalizar_numero(
            valor,
        ),
        casas,
    )


def extrair_valor_odd(
    valor: Any,
) -> float:
    """
    Extrai o valor decimal de uma odd.

    Aceita:

    - número direto;
    - dicionário com chave odd;
    - dicionário com chave valor;
    - dicionário com chave price.
    """

    if isinstance(
        valor,
        dict,
    ):
        candidatos = (
            valor.get(
                "odd",
            ),
            valor.get(
                "valor",
            ),
            valor.get(
                "price",
            ),
            valor.get(
                "cotacao",
            ),
        )

        for candidato in candidatos:
            odd = normalizar_numero(
                candidato,
            )

            if odd > 1:
                return odd

        return 0.0

    odd = normalizar_numero(
        valor,
    )

    if odd <= 1:
        return 0.0

    return odd


def normalizar_odds(
    odds: Iterable[Any],
) -> list[float]:
    """
    Retorna somente odds decimais válidas.
    """

    resultado: list[float] = []

    for item in odds:
        odd = extrair_valor_odd(
            item,
        )

        if odd > 1:
            resultado.append(
                odd,
            )

    return resultado


def calcular_soma_probabilidades(
    odds: Iterable[Any],
) -> float:
    """
    Calcula a soma das probabilidades implícitas.

    Fórmula:

        soma = 1 / odd_1 + 1 / odd_2 + ...
    """

    odds_validas = normalizar_odds(
        odds,
    )

    if not odds_validas:
        return 0.0

    return sum(
        1.0 / odd
        for odd in odds_validas
    )


def calcular_distancia_surebet(
    soma_probabilidades: Any,
) -> float:
    """
    Calcula a distância absoluta até o limite 1.

    Exemplos:

    1.008 -> distância 0.008
    0.995 -> distância -0.005
    """

    soma = normalizar_numero(
        soma_probabilidades,
    )

    if soma <= 0:
        return 0.0

    return soma - 1.0


def calcular_distancia_percentual(
    soma_probabilidades: Any,
) -> float:
    """
    Converte a distância para percentual.

    Exemplo:

    soma 1.008 -> 0.8%
    soma 0.995 -> -0.5%
    """

    distancia = calcular_distancia_surebet(
        soma_probabilidades,
    )

    return distancia * 100


def calcular_lucro_teorico_percentual(
    soma_probabilidades: Any,
) -> float:
    """
    Calcula o retorno teórico da arbitragem.

    Fórmula:

        lucro = (1 / soma - 1) * 100

    Resultado positivo indica surebet.
    Resultado negativo indica distância econômica.
    """

    soma = normalizar_numero(
        soma_probabilidades,
    )

    if soma <= 0:
        return 0.0

    return (
        (
            1.0 / soma
        )
        - 1.0
    ) * 100


def classificar_near_surebet(
    soma_probabilidades: Any,
) -> str:
    """
    Classifica a proximidade da oportunidade.

    Faixas:

    < 1.0000        SUREBET
    1.0000–1.0030   QUASE_PRONTA
    1.0030–1.0080   MUITO_PROXIMA
    1.0080–1.0150   PROXIMA
    1.0150–1.0300   OBSERVAR
    > 1.0300        IGNORAR
    """

    soma = normalizar_numero(
        soma_probabilidades,
    )

    if soma <= 0:
        return CLASSIFICATION_DADOS_INSUFICIENTES

    if soma < 1.0:
        return CLASSIFICATION_SUREBET

    if soma <= 1.003:
        return CLASSIFICATION_QUASE_PRONTA

    if soma <= 1.008:
        return CLASSIFICATION_MUITO_PROXIMA

    if soma <= 1.015:
        return CLASSIFICATION_PROXIMA

    if soma <= 1.030:
        return CLASSIFICATION_OBSERVAR

    return CLASSIFICATION_IGNORAR


def calcular_near_score(
    soma_probabilidades: Any,
) -> float:
    """
    Calcula um score de proximidade entre 0 e 100.

    Regras gerais:

    - surebet recebe 100;
    - soma igual a 1.000 recebe próximo de 99;
    - soma igual a 1.030 recebe aproximadamente 40;
    - valores muito distantes perdem score rapidamente.
    """

    soma = normalizar_numero(
        soma_probabilidades,
    )

    if soma <= 0:
        return 0.0

    if soma < 1.0:
        return 100.0

    distancia = soma - 1.0

    if distancia <= 0.003:
        score = (
            99.0
            - (
                distancia
                / 0.003
                * 4.0
            )
        )

    elif distancia <= 0.008:
        score = (
            95.0
            - (
                (
                    distancia
                    - 0.003
                )
                / 0.005
                * 8.0
            )
        )

    elif distancia <= 0.015:
        score = (
            87.0
            - (
                (
                    distancia
                    - 0.008
                )
                / 0.007
                * 12.0
            )
        )

    elif distancia <= 0.030:
        score = (
            75.0
            - (
                (
                    distancia
                    - 0.015
                )
                / 0.015
                * 35.0
            )
        )

    else:
        score = (
            40.0
            - (
                distancia
                - 0.030
            )
            * 500
        )

    return limitar(
        score,
    )


def definir_prioridade_near(
    *,
    classificacao: str,
    near_score: Any,
) -> str:
    """
    Define a prioridade operacional.
    """

    score = limitar(
        near_score,
    )

    classificacao_normalizada = str(
        classificacao
        or ""
    ).strip().upper()

    if (
        classificacao_normalizada
        == CLASSIFICATION_SUREBET
    ):
        return PRIORITY_CRITICA

    if (
        classificacao_normalizada
        == CLASSIFICATION_QUASE_PRONTA
    ):
        return PRIORITY_URGENTE

    if (
        classificacao_normalizada
        == CLASSIFICATION_MUITO_PROXIMA
    ):
        return PRIORITY_ALTA

    if (
        classificacao_normalizada
        == CLASSIFICATION_PROXIMA
    ):
        return PRIORITY_ALTA

    if (
        classificacao_normalizada
        == CLASSIFICATION_OBSERVAR
    ):
        return (
            PRIORITY_NORMAL
            if score >= 55
            else PRIORITY_BAIXA
        )

    if (
        classificacao_normalizada
        == CLASSIFICATION_IGNORAR
    ):
        return PRIORITY_BAIXA

    return PRIORITY_SEM_DADOS


def deve_monitorar_near(
    *,
    classificacao: str,
    near_score: Any,
    score_minimo: float = 40.0,
) -> bool:
    """
    Decide se a oportunidade deve ser monitorada.
    """

    classificacao_normalizada = str(
        classificacao
        or ""
    ).strip().upper()

    if classificacao_normalizada in {
        CLASSIFICATION_SUREBET,
        CLASSIFICATION_QUASE_PRONTA,
        CLASSIFICATION_MUITO_PROXIMA,
        CLASSIFICATION_PROXIMA,
        CLASSIFICATION_OBSERVAR,
    }:
        return (
            limitar(
                near_score,
            )
            >= limitar(
                score_minimo,
            )
        )

    return False


def calcular_variacao_odd_necessaria_percentual(
    *,
    soma_probabilidades: Any,
    quantidade_odds: Any,
) -> float:
    """
    Estima a variação média necessária nas odds para
    que a soma das probabilidades chegue a 1.

    É uma aproximação distribuindo o ajuste entre
    todos os resultados.
    """

    soma = normalizar_numero(
        soma_probabilidades,
    )

    quantidade = normalizar_inteiro(
        quantidade_odds,
    )

    if (
        soma <= 0
        or quantidade <= 0
    ):
        return 0.0

    if soma <= 1:
        return 0.0

    fator_necessario = soma

    variacao_media = (
        fator_necessario
        - 1.0
    ) * 100

    return max(
        0.0,
        variacao_media,
    )


def calcular_odd_alvo_media(
    *,
    soma_probabilidades: Any,
    odd_media_atual: Any,
) -> float:
    """
    Estima a odd média necessária para atingir soma 1.

    Como todas as odds são multiplicadas pelo mesmo
    fator aproximado, a nova soma tende a 1.
    """

    soma = normalizar_numero(
        soma_probabilidades,
    )

    odd_media = normalizar_numero(
        odd_media_atual,
    )

    if (
        soma <= 0
        or odd_media <= 1
    ):
        return 0.0

    if soma <= 1:
        return odd_media

    return odd_media * soma


def calcular_confianca_near(
    *,
    quantidade_odds: Any,
    quantidade_casas: Any,
    soma_probabilidades: Any,
) -> str:
    """
    Estima a confiança da análise.

    A confiança aumenta quando:

    - há odds completas;
    - há múltiplas casas;
    - a soma está em uma faixa monitorável.
    """

    total_odds = normalizar_inteiro(
        quantidade_odds,
    )

    total_casas = normalizar_inteiro(
        quantidade_casas,
    )

    soma = normalizar_numero(
        soma_probabilidades,
    )

    pontos = 0

    if total_odds >= 3:
        pontos += 40

    elif total_odds == 2:
        pontos += 20

    if total_casas >= 10:
        pontos += 35

    elif total_casas >= 5:
        pontos += 25

    elif total_casas >= 2:
        pontos += 15

    if 0 < soma <= 1.030:
        pontos += 25

    elif 0 < soma <= 1.050:
        pontos += 10

    if pontos >= 90:
        return "MUITO_ALTA"

    if pontos >= 70:
        return "ALTA"

    if pontos >= 50:
        return "MEDIA"

    if pontos >= 25:
        return "BAIXA"

    return "MUITO_BAIXA"


def gerar_resumo_near(
    *,
    classificacao: str,
    soma_probabilidades: Any,
    near_score: Any,
) -> str:
    """
    Gera um resumo textual curto.
    """

    soma = arredondar(
        soma_probabilidades,
        6,
    )

    score = arredondar(
        near_score,
        2,
    )

    classificacao_normalizada = str(
        classificacao
        or ""
    ).strip().upper()

    if (
        classificacao_normalizada
        == CLASSIFICATION_SUREBET
    ):
        return (
            "A combinação já representa uma surebet "
            f"válida. Soma das probabilidades: {soma}."
        )

    if (
        classificacao_normalizada
        == CLASSIFICATION_QUASE_PRONTA
    ):
        return (
            "A oportunidade está praticamente pronta "
            "para se tornar uma surebet. "
            f"Near Score: {score}."
        )

    if (
        classificacao_normalizada
        == CLASSIFICATION_MUITO_PROXIMA
    ):
        return (
            "A oportunidade está muito próxima do "
            "limite de arbitragem. "
            f"Soma das probabilidades: {soma}."
        )

    if (
        classificacao_normalizada
        == CLASSIFICATION_PROXIMA
    ):
        return (
            "A oportunidade deve ser acompanhada, pois "
            "uma alteração moderada nas odds pode gerar "
            "uma surebet."
        )

    if (
        classificacao_normalizada
        == CLASSIFICATION_OBSERVAR
    ):
        return (
            "A oportunidade ainda não está próxima o "
            "suficiente, mas pode permanecer em "
            "observação."
        )

    if (
        classificacao_normalizada
        == CLASSIFICATION_IGNORAR
    ):
        return (
            "A combinação está distante do limite de "
            "arbitragem e não exige monitoramento."
        )

    return (
        "Não existem dados suficientes para avaliar "
        "a proximidade da oportunidade."
    )