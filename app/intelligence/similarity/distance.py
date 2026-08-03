from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Sequence


DISTANCE_MODULE_VERSION = "2.0.0"

METRIC_COSINE = "COSINE"
METRIC_EUCLIDEAN = "EUCLIDEAN"
METRIC_MANHATTAN = "MANHATTAN"
METRIC_CHEBYSHEV = "CHEBYSHEV"
METRIC_COMBINED = "COMBINED"

SUPPORTED_METRICS: tuple[str, ...] = (
    METRIC_COSINE,
    METRIC_EUCLIDEAN,
    METRIC_MANHATTAN,
    METRIC_CHEBYSHEV,
    METRIC_COMBINED,
)


@dataclass(slots=True)
class DistanceResult:
    """
    Resultado completo da comparação entre dois vetores.
    """

    version: str
    metric: str
    valid: bool

    vector_size: int

    cosine_similarity: float
    cosine_score: float

    euclidean_distance: float
    euclidean_score: float

    manhattan_distance: float
    manhattan_score: float

    chebyshev_distance: float
    chebyshev_score: float

    combined_score: float
    final_score: float

    classification: str
    errors: list[str]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o resultado para dicionário.
        """

        return asdict(
            self,
        )


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float finito.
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


def _normalizar_texto(
    valor: Any,
    padrao: str = "",
) -> str:
    """
    Normaliza um texto.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro do intervalo definido.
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
    casas: int = 6,
) -> float:
    """
    Converte e arredonda um número.
    """

    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _converter_vetor(
    vetor: Iterable[Any],
) -> list[float]:
    """
    Converte um iterável em lista de floats finitos.
    """

    return [
        _normalizar_numero(
            valor,
            float("nan"),
        )
        for valor in vetor
    ]


def validar_vetor(
    vetor: Iterable[Any],
    *,
    exigir_intervalo_normalizado: bool = False,
) -> dict[str, Any]:
    """
    Valida um vetor individual.

    Quando exigir_intervalo_normalizado=True,
    todos os valores devem estar entre 0 e 1.
    """

    try:
        valores = list(
            vetor,
        )
    except TypeError:
        return {
            "valido": False,
            "tamanho": 0,
            "erros": [
                "O valor informado não é um vetor iterável.",
            ],
        }

    erros: list[str] = []

    if not valores:
        erros.append(
            "O vetor está vazio.",
        )

    for indice, valor in enumerate(
        valores,
    ):
        numero = _normalizar_numero(
            valor,
            float("nan"),
        )

        if not math.isfinite(
            numero,
        ):
            erros.append(
                f"Valor inválido na posição {indice}.",
            )
            continue

        if (
            exigir_intervalo_normalizado
            and (
                numero < 0
                or numero > 1
            )
        ):
            erros.append(
                "Valor fora do intervalo 0–1 na "
                f"posição {indice}: {numero}.",
            )

    return {
        "valido": not erros,
        "tamanho": len(
            valores,
        ),
        "erros": erros,
    }


def validar_par_vetores(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
    *,
    exigir_intervalo_normalizado: bool = False,
) -> dict[str, Any]:
    """
    Valida dois vetores antes da comparação.
    """

    validacao_a = validar_vetor(
        vetor_a,
        exigir_intervalo_normalizado=(
            exigir_intervalo_normalizado
        ),
    )

    validacao_b = validar_vetor(
        vetor_b,
        exigir_intervalo_normalizado=(
            exigir_intervalo_normalizado
        ),
    )

    erros: list[str] = []

    erros.extend(
        [
            f"Vetor A: {erro}"
            for erro in validacao_a[
                "erros"
            ]
        ]
    )

    erros.extend(
        [
            f"Vetor B: {erro}"
            for erro in validacao_b[
                "erros"
            ]
        ]
    )

    if (
        validacao_a["tamanho"]
        != validacao_b["tamanho"]
    ):
        erros.append(
            "Os vetores possuem tamanhos diferentes: "
            f"{validacao_a['tamanho']} e "
            f"{validacao_b['tamanho']}.",
        )

    return {
        "valido": not erros,
        "tamanho_a": validacao_a[
            "tamanho"
        ],
        "tamanho_b": validacao_b[
            "tamanho"
        ],
        "erros": erros,
    }


def _preparar_vetores(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
    *,
    exigir_intervalo_normalizado: bool = False,
) -> tuple[
    list[float],
    list[float],
]:
    """
    Valida e converte dois vetores.
    """

    valores_a = _converter_vetor(
        vetor_a,
    )

    valores_b = _converter_vetor(
        vetor_b,
    )

    validacao = validar_par_vetores(
        valores_a,
        valores_b,
        exigir_intervalo_normalizado=(
            exigir_intervalo_normalizado
        ),
    )

    if not validacao[
        "valido"
    ]:
        raise ValueError(
            "Vetores inválidos: "
            + "; ".join(
                validacao[
                    "erros"
                ]
            )
        )

    return (
        valores_a,
        valores_b,
    )


def produto_escalar(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
) -> float:
    """
    Calcula o produto escalar de dois vetores.
    """

    valores_a, valores_b = _preparar_vetores(
        vetor_a,
        vetor_b,
    )

    return sum(
        valor_a * valor_b
        for valor_a, valor_b in zip(
            valores_a,
            valores_b,
        )
    )


def norma_euclidiana(
    vetor: Iterable[Any],
) -> float:
    """
    Calcula a norma euclidiana de um vetor.
    """

    valores = _converter_vetor(
        vetor,
    )

    validacao = validar_vetor(
        valores,
    )

    if not validacao[
        "valido"
    ]:
        raise ValueError(
            "Vetor inválido: "
            + "; ".join(
                validacao[
                    "erros"
                ]
            )
        )

    return math.sqrt(
        sum(
            valor ** 2
            for valor in valores
        )
    )


def similaridade_cosseno(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
) -> float:
    """
    Calcula a similaridade por cosseno.

    Resultado:
        1.0  = mesma direção
        0.0  = vetores ortogonais
       -1.0  = direções opostas

    Como os Feature Vectors do projeto são
    normalizados entre 0 e 1, o resultado esperado
    normalmente ficará entre 0 e 1.
    """

    valores_a, valores_b = _preparar_vetores(
        vetor_a,
        vetor_b,
    )

    norma_a = math.sqrt(
        sum(
            valor ** 2
            for valor in valores_a
        )
    )

    norma_b = math.sqrt(
        sum(
            valor ** 2
            for valor in valores_b
        )
    )

    if (
        norma_a == 0
        and norma_b == 0
    ):
        return 1.0

    if (
        norma_a == 0
        or norma_b == 0
    ):
        return 0.0

    produto = sum(
        valor_a * valor_b
        for valor_a, valor_b in zip(
            valores_a,
            valores_b,
        )
    )

    resultado = (
        produto
        / (
            norma_a
            * norma_b
        )
    )

    return max(
        -1.0,
        min(
            1.0,
            resultado,
        ),
    )


def distancia_euclidiana(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
) -> float:
    """
    Calcula a distância euclidiana.
    """

    valores_a, valores_b = _preparar_vetores(
        vetor_a,
        vetor_b,
    )

    return math.sqrt(
        sum(
            (
                valor_a
                - valor_b
            )
            ** 2
            for valor_a, valor_b in zip(
                valores_a,
                valores_b,
            )
        )
    )


def distancia_manhattan(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
) -> float:
    """
    Calcula a distância Manhattan.
    """

    valores_a, valores_b = _preparar_vetores(
        vetor_a,
        vetor_b,
    )

    return sum(
        abs(
            valor_a
            - valor_b
        )
        for valor_a, valor_b in zip(
            valores_a,
            valores_b,
        )
    )


def distancia_chebyshev(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
) -> float:
    """
    Calcula a maior diferença absoluta entre
    as posições dos vetores.
    """

    valores_a, valores_b = _preparar_vetores(
        vetor_a,
        vetor_b,
    )

    return max(
        (
            abs(
                valor_a
                - valor_b
            )
            for valor_a, valor_b in zip(
                valores_a,
                valores_b,
            )
        ),
        default=0.0,
    )


def _score_cosseno(
    similaridade: float,
) -> float:
    """
    Converte similaridade cosseno para score 0–100.
    """

    return _limitar(
        (
            similaridade
            + 1
        )
        / 2
        * 100,
    )


def _score_distancia_euclidiana(
    distancia: float,
    tamanho_vetor: int,
) -> float:
    """
    Converte distância euclidiana em score 0–100.

    Para vetores normalizados, a distância máxima
    possível é sqrt(n).
    """

    if tamanho_vetor <= 0:
        return 0.0

    distancia_maxima = math.sqrt(
        tamanho_vetor,
    )

    if distancia_maxima <= 0:
        return 100.0

    proporcao = (
        distancia
        / distancia_maxima
    )

    return _limitar(
        (
            1
            - proporcao
        )
        * 100,
    )


def _score_distancia_manhattan(
    distancia: float,
    tamanho_vetor: int,
) -> float:
    """
    Converte distância Manhattan em score 0–100.

    Para vetores normalizados, a distância máxima
    possível é igual ao tamanho do vetor.
    """

    if tamanho_vetor <= 0:
        return 0.0

    proporcao = (
        distancia
        / tamanho_vetor
    )

    return _limitar(
        (
            1
            - proporcao
        )
        * 100,
    )


def _score_distancia_chebyshev(
    distancia: float,
) -> float:
    """
    Converte distância Chebyshev em score 0–100.

    Para vetores normalizados, a distância máxima
    possível é 1.
    """

    return _limitar(
        (
            1
            - distancia
        )
        * 100,
    )


def _calcular_score_combinado(
    *,
    cosine_score: float,
    euclidean_score: float,
    manhattan_score: float,
    chebyshev_score: float,
    peso_cosseno: float = 0.45,
    peso_euclidiana: float = 0.25,
    peso_manhattan: float = 0.20,
    peso_chebyshev: float = 0.10,
) -> float:
    """
    Combina múltiplas métricas em um único score.
    """

    pesos = [
        max(
            0.0,
            peso_cosseno,
        ),
        max(
            0.0,
            peso_euclidiana,
        ),
        max(
            0.0,
            peso_manhattan,
        ),
        max(
            0.0,
            peso_chebyshev,
        ),
    ]

    soma_pesos = sum(
        pesos,
    )

    if soma_pesos <= 0:
        raise ValueError(
            "A soma dos pesos deve ser maior que zero.",
        )

    valores = [
        cosine_score,
        euclidean_score,
        manhattan_score,
        chebyshev_score,
    ]

    resultado = sum(
        valor * peso
        for valor, peso in zip(
            valores,
            pesos,
        )
    ) / soma_pesos

    return _limitar(
        resultado,
    )


def classificar_similaridade(
    score: float,
) -> str:
    """
    Classifica o score final de similaridade.
    """

    valor = _limitar(
        _normalizar_numero(
            score,
        )
    )

    if valor >= 95:
        return "QUASE_IDENTICA"

    if valor >= 85:
        return "MUITO_ALTA"

    if valor >= 70:
        return "ALTA"

    if valor >= 50:
        return "MODERADA"

    if valor >= 30:
        return "BAIXA"

    return "MUITO_BAIXA"


def comparar_vetores(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
    *,
    metrica: str = METRIC_COMBINED,
    exigir_intervalo_normalizado: bool = True,
    peso_cosseno: float = 0.45,
    peso_euclidiana: float = 0.25,
    peso_manhattan: float = 0.20,
    peso_chebyshev: float = 0.10,
) -> DistanceResult:
    """
    Executa uma comparação completa entre dois vetores.

    A métrica escolhida define o final_score.
    Todas as métricas continuam sendo calculadas
    para auditoria e análise.
    """

    metrica_normalizada = _normalizar_texto(
        metrica,
        METRIC_COMBINED,
    ).upper()

    if (
        metrica_normalizada
        not in SUPPORTED_METRICS
    ):
        raise ValueError(
            "Métrica inválida. Opções disponíveis: "
            + ", ".join(
                SUPPORTED_METRICS,
            )
            + "."
        )

    try:
        valores_a, valores_b = _preparar_vetores(
            vetor_a,
            vetor_b,
            exigir_intervalo_normalizado=(
                exigir_intervalo_normalizado
            ),
        )

    except ValueError as erro:
        return DistanceResult(
            version=DISTANCE_MODULE_VERSION,
            metric=metrica_normalizada,
            valid=False,
            vector_size=0,
            cosine_similarity=0.0,
            cosine_score=0.0,
            euclidean_distance=0.0,
            euclidean_score=0.0,
            manhattan_distance=0.0,
            manhattan_score=0.0,
            chebyshev_distance=0.0,
            chebyshev_score=0.0,
            combined_score=0.0,
            final_score=0.0,
            classification="INVALIDA",
            errors=[
                str(
                    erro,
                ),
            ],
        )

    tamanho = len(
        valores_a,
    )

    cosine_similarity = similaridade_cosseno(
        valores_a,
        valores_b,
    )

    euclidean_distance = distancia_euclidiana(
        valores_a,
        valores_b,
    )

    manhattan_distance = distancia_manhattan(
        valores_a,
        valores_b,
    )

    chebyshev_distance = distancia_chebyshev(
        valores_a,
        valores_b,
    )

    cosine_score = _score_cosseno(
        cosine_similarity,
    )

    euclidean_score = (
        _score_distancia_euclidiana(
            euclidean_distance,
            tamanho,
        )
    )

    manhattan_score = (
        _score_distancia_manhattan(
            manhattan_distance,
            tamanho,
        )
    )

    chebyshev_score = (
        _score_distancia_chebyshev(
            chebyshev_distance,
        )
    )

    combined_score = (
        _calcular_score_combinado(
            cosine_score=cosine_score,
            euclidean_score=(
                euclidean_score
            ),
            manhattan_score=(
                manhattan_score
            ),
            chebyshev_score=(
                chebyshev_score
            ),
            peso_cosseno=(
                peso_cosseno
            ),
            peso_euclidiana=(
                peso_euclidiana
            ),
            peso_manhattan=(
                peso_manhattan
            ),
            peso_chebyshev=(
                peso_chebyshev
            ),
        )
    )

    scores_por_metrica = {
        METRIC_COSINE: cosine_score,
        METRIC_EUCLIDEAN: (
            euclidean_score
        ),
        METRIC_MANHATTAN: (
            manhattan_score
        ),
        METRIC_CHEBYSHEV: (
            chebyshev_score
        ),
        METRIC_COMBINED: (
            combined_score
        ),
    }

    final_score = scores_por_metrica[
        metrica_normalizada
    ]

    return DistanceResult(
        version=DISTANCE_MODULE_VERSION,
        metric=metrica_normalizada,
        valid=True,
        vector_size=tamanho,
        cosine_similarity=_arredondar(
            cosine_similarity,
            8,
        ),
        cosine_score=_arredondar(
            cosine_score,
            4,
        ),
        euclidean_distance=_arredondar(
            euclidean_distance,
            8,
        ),
        euclidean_score=_arredondar(
            euclidean_score,
            4,
        ),
        manhattan_distance=_arredondar(
            manhattan_distance,
            8,
        ),
        manhattan_score=_arredondar(
            manhattan_score,
            4,
        ),
        chebyshev_distance=_arredondar(
            chebyshev_distance,
            8,
        ),
        chebyshev_score=_arredondar(
            chebyshev_score,
            4,
        ),
        combined_score=_arredondar(
            combined_score,
            4,
        ),
        final_score=_arredondar(
            final_score,
            4,
        ),
        classification=(
            classificar_similaridade(
                final_score,
            )
        ),
        errors=[],
    )


def calcular_similarity_score(
    vetor_a: Iterable[Any],
    vetor_b: Iterable[Any],
    *,
    metrica: str = METRIC_COMBINED,
) -> float:
    """
    Retorna somente o score final de similaridade.
    """

    resultado = comparar_vetores(
        vetor_a,
        vetor_b,
        metrica=metrica,
    )

    return resultado.final_score


def comparar_varios(
    vetor_referencia: Iterable[Any],
    candidatos: Sequence[
        Iterable[Any]
    ],
    *,
    metrica: str = METRIC_COMBINED,
) -> list[dict[str, Any]]:
    """
    Compara um vetor de referência com vários
    candidatos e mantém a ordem recebida.
    """

    referencia = list(
        vetor_referencia,
    )

    resultados: list[
        dict[str, Any]
    ] = []

    for indice, candidato in enumerate(
        candidatos,
    ):
        comparacao = comparar_vetores(
            referencia,
            candidato,
            metrica=metrica,
        )

        resultados.append(
            {
                "index": indice,
                **comparacao.to_dict(),
            }
        )

    return resultados


def ordenar_por_similaridade(
    vetor_referencia: Iterable[Any],
    candidatos: Sequence[
        Iterable[Any]
    ],
    *,
    metrica: str = METRIC_COMBINED,
    limite: int | None = None,
) -> list[dict[str, Any]]:
    """
    Compara e ordena candidatos do mais semelhante
    para o menos semelhante.
    """

    resultados = comparar_varios(
        vetor_referencia,
        candidatos,
        metrica=metrica,
    )

    resultados_validos = [
        resultado
        for resultado in resultados
        if resultado.get(
            "valid",
        )
    ]

    resultados_validos.sort(
        key=lambda item: _normalizar_numero(
            item.get(
                "final_score",
            )
        ),
        reverse=True,
    )

    if limite is None:
        return resultados_validos

    return resultados_validos[
        :max(
            0,
            int(
                limite,
            ),
        )
    ]


class DistanceCalculator:
    """
    Interface orientada a objetos para cálculo
    de distância e similaridade.
    """

    version = DISTANCE_MODULE_VERSION

    def __init__(
        self,
        *,
        metric: str = METRIC_COMBINED,
        require_normalized_range: bool = True,
        cosine_weight: float = 0.45,
        euclidean_weight: float = 0.25,
        manhattan_weight: float = 0.20,
        chebyshev_weight: float = 0.10,
    ) -> None:
        self.metric = _normalizar_texto(
            metric,
            METRIC_COMBINED,
        ).upper()

        if self.metric not in SUPPORTED_METRICS:
            raise ValueError(
                "Métrica inválida.",
            )

        self.require_normalized_range = (
            require_normalized_range
        )

        self.cosine_weight = max(
            0.0,
            cosine_weight,
        )

        self.euclidean_weight = max(
            0.0,
            euclidean_weight,
        )

        self.manhattan_weight = max(
            0.0,
            manhattan_weight,
        )

        self.chebyshev_weight = max(
            0.0,
            chebyshev_weight,
        )

    def compare(
        self,
        vector_a: Iterable[Any],
        vector_b: Iterable[Any],
    ) -> DistanceResult:
        """
        Compara dois vetores.
        """

        return comparar_vetores(
            vector_a,
            vector_b,
            metrica=self.metric,
            exigir_intervalo_normalizado=(
                self.require_normalized_range
            ),
            peso_cosseno=(
                self.cosine_weight
            ),
            peso_euclidiana=(
                self.euclidean_weight
            ),
            peso_manhattan=(
                self.manhattan_weight
            ),
            peso_chebyshev=(
                self.chebyshev_weight
            ),
        )

    def score(
        self,
        vector_a: Iterable[Any],
        vector_b: Iterable[Any],
    ) -> float:
        """
        Retorna somente o score final.
        """

        return self.compare(
            vector_a,
            vector_b,
        ).final_score

    def rank(
        self,
        reference_vector: Iterable[Any],
        candidates: Sequence[
            Iterable[Any]
        ],
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Ordena candidatos por similaridade.
        """

        resultados: list[
            dict[str, Any]
        ] = []

        referencia = list(
            reference_vector,
        )

        for indice, candidato in enumerate(
            candidates,
        ):
            comparacao = self.compare(
                referencia,
                candidato,
            )

            if not comparacao.valid:
                continue

            resultados.append(
                {
                    "index": indice,
                    **comparacao.to_dict(),
                }
            )

        resultados.sort(
            key=lambda item: _normalizar_numero(
                item.get(
                    "final_score",
                )
            ),
            reverse=True,
        )

        if limite is None:
            return resultados

        return resultados[
            :max(
                0,
                int(
                    limite,
                ),
            )
        ]