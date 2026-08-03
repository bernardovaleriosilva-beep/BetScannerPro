from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from statistics import mean
from typing import Any, Iterable, Sequence


RANKING_MODULE_VERSION = "2.0.0"

STATUS_OK = "OK"
STATUS_SEM_RESULTADOS = "SEM_RESULTADOS"


@dataclass(slots=True)
class RankingItem:
    """
    Representa um caso individual no ranking.
    """

    candidate_index: int
    similarity_score: float
    classification: str

    surebet_id: Any
    jogo_id: Any
    mercado: str

    sobreviveu: bool | None
    resultado_observado: str | None

    tempo_vida_real_minutos: float | None
    lucro_percentual: float | None
    lucro_final_percentual: float | None

    metadata: dict[str, Any]
    comparison: dict[str, Any]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return asdict(
            self,
        )


@dataclass(slots=True)
class RankingResult:
    """
    Resultado consolidado do ranking.
    """

    version: str
    status: str

    total_candidates: int
    total_valid: int
    total_filtered: int
    total_returned: int

    minimum_score: float
    top_k: int | None

    items: list[dict[str, Any]]
    statistics: dict[str, Any]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return asdict(
            self,
        )


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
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


def _normalizar_inteiro(
    valor: Any,
    padrao: int = 0,
) -> int:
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


def _normalizar_texto(
    valor: Any,
    padrao: str = "SEM_DADOS",
) -> str:
    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_booleano_opcional(
    valor: Any,
) -> bool | None:
    if valor is None:
        return None

    if isinstance(
        valor,
        bool,
    ):
        return valor

    if isinstance(
        valor,
        str,
    ):
        texto = valor.strip().lower()

        if texto in {
            "1",
            "true",
            "sim",
            "yes",
            "sobreviveu",
            "ativo",
            "ativa",
        }:
            return True

        if texto in {
            "0",
            "false",
            "nao",
            "não",
            "no",
            "desapareceu",
            "inativo",
            "inativa",
        }:
            return False

        return None

    if isinstance(
        valor,
        (
            int,
            float,
        ),
    ):
        return bool(
            valor,
        )

    return None


def _normalizar_objeto(
    valor: Any,
) -> dict[str, Any]:
    if isinstance(
        valor,
        dict,
    ):
        return valor

    return {}


def _normalizar_lista(
    valor: Any,
) -> list[Any]:
    if isinstance(
        valor,
        list,
    ):
        return valor

    return []


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    return max(
        minimo,
        min(
            maximo,
            valor,
        ),
    )


def _arredondar(
    valor: Any,
    casas: int = 4,
) -> float:
    return round(
        _normalizar_numero(
            valor,
        ),
        casas,
    )


def _obter_score(
    candidato: dict[str, Any],
) -> float:
    candidatos = [
        candidato.get(
            "similarity_score",
        ),
        candidato.get(
            "final_score",
        ),
        candidato.get(
            "combined_score",
        ),
        candidato.get(
            "score",
        ),
    ]

    for valor in candidatos:
        if valor is not None:
            return _limitar(
                _normalizar_numero(
                    valor,
                )
            )

    comparacao = _normalizar_objeto(
        candidato.get(
            "comparison",
        )
    )

    for chave in (
        "final_score",
        "combined_score",
        "score",
    ):
        if comparacao.get(
            chave,
        ) is not None:
            return _limitar(
                _normalizar_numero(
                    comparacao.get(
                        chave,
                    )
                )
            )

    return 0.0


def _obter_classificacao(
    candidato: dict[str, Any],
) -> str:
    classificacao = candidato.get(
        "classification",
    )

    if classificacao is not None:
        return _normalizar_texto(
            classificacao,
        )

    comparacao = _normalizar_objeto(
        candidato.get(
            "comparison",
        )
    )

    return _normalizar_texto(
        comparacao.get(
            "classification",
        ),
    )


def _obter_metadata(
    candidato: dict[str, Any],
) -> dict[str, Any]:
    metadata = _normalizar_objeto(
        candidato.get(
            "metadata",
        )
    )

    if metadata:
        return metadata

    feature_vector = _normalizar_objeto(
        candidato.get(
            "feature_vector",
        )
    )

    return _normalizar_objeto(
        feature_vector.get(
            "metadata",
        )
    )


def _obter_comparacao(
    candidato: dict[str, Any],
) -> dict[str, Any]:
    comparacao = _normalizar_objeto(
        candidato.get(
            "comparison",
        )
    )

    if comparacao:
        return comparacao

    campos = {
        chave: candidato.get(
            chave,
        )
        for chave in (
            "version",
            "metric",
            "valid",
            "vector_size",
            "cosine_similarity",
            "cosine_score",
            "euclidean_distance",
            "euclidean_score",
            "manhattan_distance",
            "manhattan_score",
            "chebyshev_distance",
            "chebyshev_score",
            "combined_score",
            "final_score",
            "classification",
            "errors",
        )
        if chave in candidato
    }

    return campos


def _obter_identificador_deduplicacao(
    candidato: dict[str, Any],
) -> str:
    metadata = _obter_metadata(
        candidato,
    )

    surebet_id = metadata.get(
        "surebet_id",
        candidato.get(
            "surebet_id",
        ),
    )

    if surebet_id is not None:
        return (
            "surebet:"
            + str(
                surebet_id,
            )
        )

    jogo_id = metadata.get(
        "jogo_id",
        candidato.get(
            "jogo_id",
        ),
    )

    mercado = _normalizar_texto(
        metadata.get(
            "mercado",
            candidato.get(
                "mercado",
            ),
        ),
    )

    registrado_em = metadata.get(
        "registrado_em",
        candidato.get(
            "registrado_em",
        ),
    )

    index = candidato.get(
        "candidate_index",
        candidato.get(
            "index",
        ),
    )

    return (
        f"jogo:{jogo_id}"
        f"|mercado:{mercado}"
        f"|registrado:{registrado_em}"
        f"|index:{index}"
    )


def _obter_valor_opcional(
    candidato: dict[str, Any],
    metadata: dict[str, Any],
    *chaves: str,
) -> float | None:
    for chave in chaves:
        valor = candidato.get(
            chave,
        )

        if valor is None:
            valor = metadata.get(
                chave,
            )

        if valor is not None:
            numero = _normalizar_numero(
                valor,
                float("nan"),
            )

            if math.isfinite(
                numero,
            ):
                return numero

    return None


def _converter_item(
    candidato: dict[str, Any],
    indice_padrao: int,
) -> RankingItem:
    metadata = _obter_metadata(
        candidato,
    )

    comparacao = _obter_comparacao(
        candidato,
    )

    candidate_index = _normalizar_inteiro(
        candidato.get(
            "candidate_index",
            candidato.get(
                "index",
                indice_padrao,
            ),
        ),
        indice_padrao,
    )

    sobreviveu = _normalizar_booleano_opcional(
        candidato.get(
            "sobreviveu",
            metadata.get(
                "sobreviveu",
            ),
        )
    )

    return RankingItem(
        candidate_index=(
            candidate_index
        ),
        similarity_score=_arredondar(
            _obter_score(
                candidato,
            )
        ),
        classification=(
            _obter_classificacao(
                candidato,
            )
        ),
        surebet_id=metadata.get(
            "surebet_id",
            candidato.get(
                "surebet_id",
            ),
        ),
        jogo_id=metadata.get(
            "jogo_id",
            candidato.get(
                "jogo_id",
            ),
        ),
        mercado=_normalizar_texto(
            metadata.get(
                "mercado",
                candidato.get(
                    "mercado",
                ),
            ),
        ),
        sobreviveu=sobreviveu,
        resultado_observado=(
            metadata.get(
                "resultado_observado",
                candidato.get(
                    "resultado_observado",
                ),
            )
        ),
        tempo_vida_real_minutos=(
            _obter_valor_opcional(
                candidato,
                metadata,
                "tempo_vida_real_minutos",
                "average_survival_minutes",
            )
        ),
        lucro_percentual=(
            _obter_valor_opcional(
                candidato,
                metadata,
                "lucro_percentual",
            )
        ),
        lucro_final_percentual=(
            _obter_valor_opcional(
                candidato,
                metadata,
                "lucro_final_percentual",
            )
        ),
        metadata=metadata,
        comparison=comparacao,
    )


def ordenar_candidatos(
    candidatos: Sequence[
        dict[str, Any]
    ],
) -> list[dict[str, Any]]:
    """
    Ordena candidatos do maior para o menor score.
    """

    validos = [
        candidato
        for candidato in candidatos
        if isinstance(
            candidato,
            dict,
        )
    ]

    return sorted(
        validos,
        key=_obter_score,
        reverse=True,
    )


def filtrar_score_minimo(
    candidatos: Sequence[
        dict[str, Any]
    ],
    *,
    score_minimo: float = 0.0,
) -> list[dict[str, Any]]:
    """
    Mantém apenas candidatos acima do score mínimo.
    """

    limite = _limitar(
        _normalizar_numero(
            score_minimo,
        )
    )

    return [
        candidato
        for candidato in candidatos
        if isinstance(
            candidato,
            dict,
        )
        and _obter_score(
            candidato,
        )
        >= limite
    ]


def remover_duplicados(
    candidatos: Sequence[
        dict[str, Any]
    ],
) -> list[dict[str, Any]]:
    """
    Remove duplicidades mantendo o candidato com
    maior score para cada identificador.
    """

    melhores: dict[
        str,
        dict[str, Any],
    ] = {}

    for candidato in candidatos:
        if not isinstance(
            candidato,
            dict,
        ):
            continue

        chave = _obter_identificador_deduplicacao(
            candidato,
        )

        atual = melhores.get(
            chave,
        )

        if (
            atual is None
            or _obter_score(
                candidato,
            )
            > _obter_score(
                atual,
            )
        ):
            melhores[
                chave
            ] = candidato

    return ordenar_candidatos(
        list(
            melhores.values(),
        )
    )


def limitar_top_k(
    candidatos: Sequence[
        dict[str, Any]
    ],
    *,
    top_k: int | None = 10,
) -> list[dict[str, Any]]:
    """
    Limita a quantidade de candidatos retornados.
    """

    if top_k is None:
        return list(
            candidatos,
        )

    limite = max(
        0,
        _normalizar_inteiro(
            top_k,
        ),
    )

    return list(
        candidatos,
    )[:limite]


def _calcular_media_opcional(
    valores: Iterable[
        float | None
    ],
) -> float | None:
    validos = [
        valor
        for valor in valores
        if valor is not None
        and math.isfinite(
            valor,
        )
    ]

    if not validos:
        return None

    return mean(
        validos,
    )


def calcular_estatisticas(
    itens: Sequence[
        RankingItem
    ],
) -> dict[str, Any]:
    """
    Calcula estatísticas agregadas dos melhores casos.
    """

    total = len(
        itens,
    )

    sobreviventes = [
        item
        for item in itens
        if item.sobreviveu is True
    ]

    desaparecidos = [
        item
        for item in itens
        if item.sobreviveu is False
    ]

    sem_rotulo = [
        item
        for item in itens
        if item.sobreviveu is None
    ]

    rotulados = (
        len(
            sobreviventes,
        )
        + len(
            desaparecidos,
        )
    )

    taxa_sobrevivencia = (
        (
            len(
                sobreviventes,
            )
            / rotulados
        )
        * 100
        if rotulados > 0
        else None
    )

    taxa_desaparecimento = (
        (
            len(
                desaparecidos,
            )
            / rotulados
        )
        * 100
        if rotulados > 0
        else None
    )

    score_medio = _calcular_media_opcional(
        item.similarity_score
        for item in itens
    )

    tempo_medio = _calcular_media_opcional(
        item.tempo_vida_real_minutos
        for item in itens
    )

    lucro_inicial_medio = _calcular_media_opcional(
        item.lucro_percentual
        for item in itens
    )

    lucro_final_medio = _calcular_media_opcional(
        item.lucro_final_percentual
        for item in itens
    )

    melhor_score = (
        max(
            (
                item.similarity_score
                for item in itens
            ),
            default=0.0,
        )
    )

    menor_score = (
        min(
            (
                item.similarity_score
                for item in itens
            ),
            default=0.0,
        )
    )

    return {
        "total_casos": total,
        "casos_rotulados": rotulados,
        "casos_sem_rotulo": len(
            sem_rotulo,
        ),
        "sobreviventes": len(
            sobreviventes,
        ),
        "desaparecidos": len(
            desaparecidos,
        ),
        "taxa_sobrevivencia_percentual": (
            round(
                taxa_sobrevivencia,
                2,
            )
            if taxa_sobrevivencia
            is not None
            else None
        ),
        "taxa_desaparecimento_percentual": (
            round(
                taxa_desaparecimento,
                2,
            )
            if taxa_desaparecimento
            is not None
            else None
        ),
        "similaridade_media": (
            round(
                score_medio,
                4,
            )
            if score_medio
            is not None
            else None
        ),
        "melhor_similarity_score": (
            round(
                melhor_score,
                4,
            )
        ),
        "menor_similarity_score": (
            round(
                menor_score,
                4,
            )
        ),
        "tempo_medio_vida_minutos": (
            round(
                tempo_medio,
                4,
            )
            if tempo_medio
            is not None
            else None
        ),
        "lucro_inicial_medio_percentual": (
            round(
                lucro_inicial_medio,
                4,
            )
            if lucro_inicial_medio
            is not None
            else None
        ),
        "lucro_final_medio_percentual": (
            round(
                lucro_final_medio,
                4,
            )
            if lucro_final_medio
            is not None
            else None
        ),
    }


def construir_ranking(
    candidatos: Sequence[
        dict[str, Any]
    ],
    *,
    score_minimo: float = 0.0,
    top_k: int | None = 10,
    remover_repetidos: bool = True,
) -> RankingResult:
    """
    Constrói o ranking completo de similaridade.
    """

    candidatos_validos = [
        candidato
        for candidato in candidatos
        if isinstance(
            candidato,
            dict,
        )
        and candidato.get(
            "valid",
            True,
        )
    ]

    ordenados = ordenar_candidatos(
        candidatos_validos,
    )

    if remover_repetidos:
        ordenados = remover_duplicados(
            ordenados,
        )

    filtrados = filtrar_score_minimo(
        ordenados,
        score_minimo=score_minimo,
    )

    limitados = limitar_top_k(
        filtrados,
        top_k=top_k,
    )

    itens = [
        _converter_item(
            candidato,
            indice,
        )
        for indice, candidato in enumerate(
            limitados,
        )
    ]

    status = (
        STATUS_OK
        if itens
        else STATUS_SEM_RESULTADOS
    )

    return RankingResult(
        version=RANKING_MODULE_VERSION,
        status=status,
        total_candidates=len(
            candidatos,
        ),
        total_valid=len(
            candidatos_validos,
        ),
        total_filtered=len(
            filtrados,
        ),
        total_returned=len(
            itens,
        ),
        minimum_score=_arredondar(
            score_minimo,
        ),
        top_k=top_k,
        items=[
            item.to_dict()
            for item in itens
        ],
        statistics=calcular_estatisticas(
            itens,
        ),
    )


def separar_por_resultado(
    ranking: RankingResult
    | dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """
    Separa os itens por resultado observado.
    """

    if isinstance(
        ranking,
        RankingResult,
    ):
        itens = ranking.items
    else:
        itens = _normalizar_lista(
            ranking.get(
                "items",
            )
        )

    sobreviventes: list[
        dict[str, Any]
    ] = []

    desaparecidos: list[
        dict[str, Any]
    ] = []

    sem_rotulo: list[
        dict[str, Any]
    ] = []

    for item in itens:
        if not isinstance(
            item,
            dict,
        ):
            continue

        sobreviveu = (
            _normalizar_booleano_opcional(
                item.get(
                    "sobreviveu",
                )
            )
        )

        if sobreviveu is True:
            sobreviventes.append(
                item,
            )

        elif sobreviveu is False:
            desaparecidos.append(
                item,
            )

        else:
            sem_rotulo.append(
                item,
            )

    return {
        "sobreviventes": sobreviventes,
        "desaparecidos": desaparecidos,
        "sem_rotulo": sem_rotulo,
    }


def obter_top_matches(
    ranking: RankingResult
    | dict[str, Any],
    *,
    limite: int = 5,
) -> list[dict[str, Any]]:
    """
    Retorna somente os melhores itens.
    """

    if isinstance(
        ranking,
        RankingResult,
    ):
        itens = ranking.items
    else:
        itens = _normalizar_lista(
            ranking.get(
                "items",
            )
        )

    return [
        item
        for item in itens
        if isinstance(
            item,
            dict,
        )
    ][
        :max(
            0,
            _normalizar_inteiro(
                limite,
            ),
        )
    ]


class SimilarityRanking:
    """
    Interface orientada a objetos para o ranking.
    """

    version = RANKING_MODULE_VERSION

    def __init__(
        self,
        *,
        minimum_score: float = 0.0,
        top_k: int | None = 10,
        deduplicate: bool = True,
    ) -> None:
        self.minimum_score = _limitar(
            _normalizar_numero(
                minimum_score,
            )
        )

        self.top_k = top_k
        self.deduplicate = deduplicate

    def build(
        self,
        candidates: Sequence[
            dict[str, Any]
        ],
    ) -> RankingResult:
        return construir_ranking(
            candidates,
            score_minimo=(
                self.minimum_score
            ),
            top_k=self.top_k,
            remover_repetidos=(
                self.deduplicate
            ),
        )

    def top_matches(
        self,
        candidates: Sequence[
            dict[str, Any]
        ],
        *,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        ranking = self.build(
            candidates,
        )

        return obter_top_matches(
            ranking,
            limite=limit,
        )

    def statistics(
        self,
        candidates: Sequence[
            dict[str, Any]
        ],
    ) -> dict[str, Any]:
        return self.build(
            candidates,
        ).statistics