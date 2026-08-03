from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from app.ml.dataset_builder import (
    DatasetResult,
    DatasetSample,
)


FEATURE_ENGINEERING_VERSION = "1.0.0"

CATEGORIA_DESCONHECIDA = "__DESCONHECIDA__"
CATEGORIA_AUSENTE = "__SEM_DADOS__"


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
    Converte um valor em inteiro.
    """

    try:
        return int(
            float(valor),
        )
    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_texto(
    valor: Any,
    padrao: str = CATEGORIA_AUSENTE,
) -> str:
    """
    Normaliza um valor categórico.
    """

    texto = str(
        valor or "",
    ).strip()

    if not texto:
        return padrao

    return texto.upper()


def _limitar(
    valor: float,
    minimo: float = 0.0,
    maximo: float = 1.0,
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


def _dividir_seguro(
    numerador: Any,
    denominador: Any,
    padrao: float = 0.0,
) -> float:
    """
    Realiza uma divisão sem gerar erro por zero.
    """

    valor_numerador = _normalizar_numero(
        numerador,
    )

    valor_denominador = _normalizar_numero(
        denominador,
    )

    if valor_denominador == 0:
        return padrao

    resultado = (
        valor_numerador
        / valor_denominador
    )

    if not math.isfinite(
        resultado,
    ):
        return padrao

    return resultado


def _nome_feature_categoria(
    feature: str,
    categoria: str,
) -> str:
    """
    Gera o nome de uma feature one-hot.
    """

    feature_limpa = (
        str(feature)
        .strip()
        .lower()
        .replace(" ", "_")
    )

    categoria_limpa = (
        str(categoria)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("/", "_")
        .replace("-", "_")
        .replace(".", "_")
    )

    return (
        f"{feature_limpa}"
        f"__{categoria_limpa}"
    )


def _garantir_diretorio(
    caminho: Path,
) -> None:
    """
    Cria o diretório pai do arquivo.
    """

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True,
    )


def _ordenar_categorias(
    categorias: Iterable[str],
) -> list[str]:
    """
    Remove duplicidades e ordena categorias.
    """

    categorias_normalizadas = {
        _normalizar_texto(
            categoria,
        )
        for categoria in categorias
    }

    categorias_normalizadas.add(
        CATEGORIA_DESCONHECIDA,
    )

    categorias_normalizadas.add(
        CATEGORIA_AUSENTE,
    )

    return sorted(
        categorias_normalizadas,
    )


def _extrair_features_numericas(
    sample: DatasetSample,
    nomes: list[str],
) -> dict[str, float]:
    """
    Extrai as features numéricas da amostra.
    """

    return {
        nome: _normalizar_numero(
            sample.features.get(
                nome,
            )
        )
        for nome in nomes
    }


def _extrair_features_categoricas(
    sample: DatasetSample,
    nomes: list[str],
) -> dict[str, str]:
    """
    Extrai as features categóricas da amostra.
    """

    return {
        nome: _normalizar_texto(
            sample.features.get(
                nome,
            )
        )
        for nome in nomes
    }


def _calcular_features_derivadas(
    features: dict[str, Any],
) -> dict[str, float]:
    """
    Cria atributos derivados a partir das features
    originais.

    Nenhum campo alvo é utilizado neste cálculo.
    """

    lucro_percentual = _normalizar_numero(
        features.get(
            "lucro_percentual",
        )
    )

    investimento_total = _normalizar_numero(
        features.get(
            "investimento_total",
        )
    )

    retorno_garantido = _normalizar_numero(
        features.get(
            "retorno_garantido",
        )
    )

    lucro_estimado = _normalizar_numero(
        features.get(
            "lucro_estimado",
        )
    )

    soma_probabilidades = _normalizar_numero(
        features.get(
            "soma_probabilidades",
        )
    )

    opportunity_score = _normalizar_numero(
        features.get(
            "opportunity_score",
        )
    )

    opportunity_intelligence_score = (
        _normalizar_numero(
            features.get(
                "opportunity_intelligence_score",
            )
        )
    )

    surebet_intelligence_score = (
        _normalizar_numero(
            features.get(
                "surebet_intelligence_score",
            )
        )
    )

    decision_score = _normalizar_numero(
        features.get(
            "decision_score",
        )
    )

    ai_recommendation_score = (
        _normalizar_numero(
            features.get(
                "ai_recommendation_score",
            )
        )
    )

    prediction_score = _normalizar_numero(
        features.get(
            "prediction_score",
        )
    )

    survival_probability = _normalizar_numero(
        features.get(
            "survival_probability",
        )
    )

    disappearance_probability = (
        _normalizar_numero(
            features.get(
                "disappearance_probability",
            )
        )
    )

    improvement_probability = (
        _normalizar_numero(
            features.get(
                "improvement_probability",
            )
        )
    )

    estimated_lifetime_minutes = (
        _normalizar_numero(
            features.get(
                "estimated_lifetime_minutes",
            )
        )
    )

    quantidade_mudancas = max(
        0,
        _normalizar_inteiro(
            features.get(
                "quantidade_mudancas",
            )
        ),
    )

    total_odds = max(
        0,
        _normalizar_inteiro(
            features.get(
                "total_odds",
            )
        ),
    )

    tendencias_subindo = max(
        0,
        _normalizar_inteiro(
            features.get(
                "tendencias_subindo",
            )
        ),
    )

    tendencias_caindo = max(
        0,
        _normalizar_inteiro(
            features.get(
                "tendencias_caindo",
            )
        ),
    )

    tendencias_estaveis = max(
        0,
        _normalizar_inteiro(
            features.get(
                "tendencias_estaveis",
            )
        ),
    )

    tendencias_indefinidas = max(
        0,
        _normalizar_inteiro(
            features.get(
                "tendencias_indefinidas",
            )
        ),
    )

    odds_em_alerta = max(
        0,
        _normalizar_inteiro(
            features.get(
                "odds_em_alerta",
            )
        ),
    )

    quantidade_casas = max(
        0,
        _normalizar_inteiro(
            features.get(
                "quantidade_casas",
            )
        ),
    )

    confianca_media_previsoes_odds = (
        _normalizar_numero(
            features.get(
                "confianca_media_previsoes_odds",
            )
        )
    )

    scores_principais = [
        opportunity_score,
        opportunity_intelligence_score,
        surebet_intelligence_score,
        decision_score,
        ai_recommendation_score,
        prediction_score,
    ]

    scores_validos = [
        score
        for score in scores_principais
        if score > 0
    ]

    score_medio = (
        sum(scores_validos)
        / len(scores_validos)
        if scores_validos
        else 0.0
    )

    score_minimo = (
        min(scores_validos)
        if scores_validos
        else 0.0
    )

    score_maximo = (
        max(scores_validos)
        if scores_validos
        else 0.0
    )

    dispersao_scores = (
        score_maximo
        - score_minimo
    )

    proporcao_subindo = _dividir_seguro(
        tendencias_subindo,
        total_odds,
    )

    proporcao_caindo = _dividir_seguro(
        tendencias_caindo,
        total_odds,
    )

    proporcao_estavel = _dividir_seguro(
        tendencias_estaveis,
        total_odds,
    )

    proporcao_indefinida = _dividir_seguro(
        tendencias_indefinidas,
        total_odds,
    )

    proporcao_alertas = _dividir_seguro(
        odds_em_alerta,
        total_odds,
    )

    retorno_sobre_investimento = (
        _dividir_seguro(
            lucro_estimado,
            investimento_total,
        )
    )

    retorno_bruto_relativo = (
        _dividir_seguro(
            retorno_garantido,
            investimento_total,
        )
    )

    margem_surebet = (
        max(
            0.0,
            1.0 - soma_probabilidades,
        )
    )

    indice_consenso = _limitar(
        1.0
        - (
            dispersao_scores
            / 100
        ),
    )

    indice_tendencia = _limitar(
        (
            proporcao_subindo
            - proporcao_caindo
            + 1
        )
        / 2,
    )

    indice_risco = _limitar(
        (
            disappearance_probability
            / 100
        )
        * 0.50
        + proporcao_alertas * 0.30
        + _limitar(
            quantidade_mudancas
            / 20,
        )
        * 0.20,
    )

    indice_confianca = _limitar(
        (
            score_medio
            / 100
        )
        * 0.45
        + (
            survival_probability
            / 100
        )
        * 0.20
        + (
            confianca_media_previsoes_odds
            / 100
        )
        * 0.20
        + indice_consenso * 0.15,
    )

    indice_potencial = _limitar(
        (
            improvement_probability
            / 100
        )
        * 0.35
        + (
            lucro_percentual
            / 10
        )
        * 0.25
        + proporcao_subindo * 0.25
        + indice_consenso * 0.15,
    )

    densidade_casas = _dividir_seguro(
        quantidade_casas,
        total_odds,
    )

    mudancas_por_odd = _dividir_seguro(
        quantidade_mudancas,
        total_odds,
    )

    vida_estimativa_normalizada = _limitar(
        estimated_lifetime_minutes
        / 60,
    )

    return {
        "derived_score_medio": round(
            score_medio,
            6,
        ),
        "derived_score_minimo": round(
            score_minimo,
            6,
        ),
        "derived_score_maximo": round(
            score_maximo,
            6,
        ),
        "derived_dispersao_scores": round(
            dispersao_scores,
            6,
        ),
        "derived_indice_consenso": round(
            indice_consenso,
            6,
        ),
        "derived_proporcao_subindo": round(
            proporcao_subindo,
            6,
        ),
        "derived_proporcao_caindo": round(
            proporcao_caindo,
            6,
        ),
        "derived_proporcao_estavel": round(
            proporcao_estavel,
            6,
        ),
        "derived_proporcao_indefinida": round(
            proporcao_indefinida,
            6,
        ),
        "derived_proporcao_alertas": round(
            proporcao_alertas,
            6,
        ),
        "derived_indice_tendencia": round(
            indice_tendencia,
            6,
        ),
        "derived_indice_risco": round(
            indice_risco,
            6,
        ),
        "derived_indice_confianca": round(
            indice_confianca,
            6,
        ),
        "derived_indice_potencial": round(
            indice_potencial,
            6,
        ),
        "derived_retorno_sobre_investimento": round(
            retorno_sobre_investimento,
            6,
        ),
        "derived_retorno_bruto_relativo": round(
            retorno_bruto_relativo,
            6,
        ),
        "derived_margem_surebet": round(
            margem_surebet,
            6,
        ),
        "derived_densidade_casas": round(
            densidade_casas,
            6,
        ),
        "derived_mudancas_por_odd": round(
            mudancas_por_odd,
            6,
        ),
        "derived_vida_estimativa_normalizada": round(
            vida_estimativa_normalizada,
            6,
        ),
    }


@dataclass(slots=True)
class FeatureSchema:
    """
    Define o contrato das features utilizadas
    no treinamento e na inferência.
    """

    version: str
    target_name: str

    features_numericas_originais: list[str]
    features_categoricas_originais: list[str]

    categorias_por_feature: dict[
        str,
        list[str],
    ]

    features_derivadas: list[str]
    colunas_finais: list[str]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o esquema em dicionário.
        """

        return asdict(
            self,
        )


@dataclass(slots=True)
class EngineeredSample:
    """
    Representa uma amostra completamente numérica.
    """

    features: dict[str, float]
    target: bool | float | str
    contexto: dict[str, Any]


@dataclass(slots=True)
class EngineeredDataset:
    """
    Dataset transformado e pronto para bibliotecas
    de Machine Learning.
    """

    schema: FeatureSchema
    samples: list[EngineeredSample]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o dataset para formato serializável.
        """

        return {
            "schema": self.schema.to_dict(),
            "samples": [
                {
                    "features": sample.features,
                    "target": sample.target,
                    "contexto": sample.contexto,
                }
                for sample in self.samples
            ],
        }


def criar_feature_schema(
    dataset: DatasetResult,
) -> FeatureSchema:
    """
    Aprende as categorias existentes no dataset
    e cria uma ordem estável das colunas.

    O esquema criado deve ser reutilizado durante
    a inferência para manter a mesma matriz.
    """

    categorias_por_feature: dict[
        str,
        list[str],
    ] = {}

    for feature in (
        dataset.features_categoricas
    ):
        categorias = []

        for sample in dataset.samples:
            categorias.append(
                _normalizar_texto(
                    sample.features.get(
                        feature,
                    )
                )
            )

        categorias_por_feature[
            feature
        ] = _ordenar_categorias(
            categorias,
        )

    exemplo_features = {
        nome: 0.0
        for nome in (
            dataset.features_numericas
        )
    }

    features_derivadas = sorted(
        _calcular_features_derivadas(
            exemplo_features,
        ).keys()
    )

    colunas_finais: list[str] = []

    colunas_finais.extend(
        dataset.features_numericas,
    )

    colunas_finais.extend(
        features_derivadas,
    )

    for feature in (
        dataset.features_categoricas
    ):
        categorias = (
            categorias_por_feature.get(
                feature,
                [],
            )
        )

        for categoria in categorias:
            colunas_finais.append(
                _nome_feature_categoria(
                    feature,
                    categoria,
                )
            )

    return FeatureSchema(
        version=(
            FEATURE_ENGINEERING_VERSION
        ),
        target_name=(
            dataset.target_name
        ),
        features_numericas_originais=list(
            dataset.features_numericas,
        ),
        features_categoricas_originais=list(
            dataset.features_categoricas,
        ),
        categorias_por_feature=(
            categorias_por_feature
        ),
        features_derivadas=(
            features_derivadas
        ),
        colunas_finais=(
            colunas_finais
        ),
    )


def transformar_features(
    features: dict[str, Any],
    schema: FeatureSchema,
) -> dict[str, float]:
    """
    Aplica o esquema em um conjunto de features.

    Todas as colunas previstas pelo schema são
    preenchidas, mesmo quando o dado está ausente.
    """

    resultado = {
        coluna: 0.0
        for coluna in schema.colunas_finais
    }

    numericas: dict[
        str,
        float,
    ] = {}

    for feature in (
        schema.features_numericas_originais
    ):
        valor = _normalizar_numero(
            features.get(
                feature,
            )
        )

        numericas[feature] = valor
        resultado[feature] = valor

    derivadas = _calcular_features_derivadas(
        numericas,
    )

    for feature in (
        schema.features_derivadas
    ):
        resultado[feature] = (
            _normalizar_numero(
                derivadas.get(
                    feature,
                )
            )
        )

    for feature in (
        schema.features_categoricas_originais
    ):
        categoria = _normalizar_texto(
            features.get(
                feature,
            )
        )

        categorias_conhecidas = (
            schema.categorias_por_feature.get(
                feature,
                [],
            )
        )

        if categoria not in categorias_conhecidas:
            categoria = (
                CATEGORIA_DESCONHECIDA
            )

        coluna = _nome_feature_categoria(
            feature,
            categoria,
        )

        if coluna in resultado:
            resultado[coluna] = 1.0

    return resultado


def transformar_sample(
    sample: DatasetSample,
    schema: FeatureSchema,
) -> EngineeredSample:
    """
    Transforma uma amostra individual.
    """

    return EngineeredSample(
        features=transformar_features(
            sample.features,
            schema,
        ),
        target=sample.target,
        contexto=dict(
            sample.contexto,
        ),
    )


def transformar_dataset(
    dataset: DatasetResult,
    *,
    schema: FeatureSchema | None = None,
) -> EngineeredDataset:
    """
    Converte todas as amostras para uma matriz
    estritamente numérica.

    Quando nenhum esquema é fornecido, um novo é
    aprendido a partir do dataset.
    """

    schema_utilizado = (
        schema
        if schema is not None
        else criar_feature_schema(
            dataset,
        )
    )

    if (
        schema_utilizado.target_name
        != dataset.target_name
    ):
        raise ValueError(
            "O alvo do schema é diferente do "
            "alvo do dataset.",
        )

    samples = [
        transformar_sample(
            sample,
            schema_utilizado,
        )
        for sample in dataset.samples
    ]

    return EngineeredDataset(
        schema=schema_utilizado,
        samples=samples,
    )


def obter_matriz_numerica(
    dataset: EngineeredDataset,
) -> tuple[
    list[list[float]],
    list[bool | float | str],
    list[str],
]:
    """
    Retorna X, y e a ordem das colunas.

    O formato é compatível com bibliotecas como
    scikit-learn, XGBoost e LightGBM.
    """

    colunas = list(
        dataset.schema.colunas_finais,
    )

    matriz = [
        [
            _normalizar_numero(
                sample.features.get(
                    coluna,
                )
            )
            for coluna in colunas
        ]
        for sample in dataset.samples
    ]

    targets = [
        sample.target
        for sample in dataset.samples
    ]

    return (
        matriz,
        targets,
        colunas,
    )


def obter_registros_numericos(
    dataset: EngineeredDataset,
) -> list[dict[str, Any]]:
    """
    Retorna registros tabulares contendo features,
    contexto e alvo.
    """

    registros: list[
        dict[str, Any]
    ] = []

    for sample in dataset.samples:
        registros.append(
            {
                **sample.contexto,
                **sample.features,
                dataset.schema.target_name: (
                    sample.target
                ),
            }
        )

    return registros


def salvar_feature_schema(
    schema: FeatureSchema,
    destino: Path | str,
) -> Path:
    """
    Salva o esquema de features em JSON.
    """

    caminho = Path(
        destino,
    )

    _garantir_diretorio(
        caminho,
    )

    caminho.write_text(
        json.dumps(
            schema.to_dict(),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return caminho


def carregar_feature_schema(
    origem: Path | str,
) -> FeatureSchema:
    """
    Carrega um esquema anteriormente salvo.
    """

    caminho = Path(
        origem,
    )

    if not caminho.exists():
        raise FileNotFoundError(
            f"Feature Schema não encontrado: "
            f"{caminho}",
        )

    dados = json.loads(
        caminho.read_text(
            encoding="utf-8",
        )
    )

    if not isinstance(
        dados,
        dict,
    ):
        raise ValueError(
            "O arquivo do Feature Schema "
            "possui formato inválido.",
        )

    categorias_brutas = dados.get(
        "categorias_por_feature",
        {},
    )

    categorias_por_feature = {
        str(feature): [
            str(categoria)
            for categoria in categorias
        ]
        for feature, categorias
        in categorias_brutas.items()
        if isinstance(
            categorias,
            list,
        )
    }

    return FeatureSchema(
        version=str(
            dados.get(
                "version",
                FEATURE_ENGINEERING_VERSION,
            )
        ),
        target_name=str(
            dados.get(
                "target_name",
                "sobreviveu",
            )
        ),
        features_numericas_originais=[
            str(item)
            for item in dados.get(
                "features_numericas_originais",
                [],
            )
        ],
        features_categoricas_originais=[
            str(item)
            for item in dados.get(
                "features_categoricas_originais",
                [],
            )
        ],
        categorias_por_feature=(
            categorias_por_feature
        ),
        features_derivadas=[
            str(item)
            for item in dados.get(
                "features_derivadas",
                [],
            )
        ],
        colunas_finais=[
            str(item)
            for item in dados.get(
                "colunas_finais",
                [],
            )
        ],
    )


def exportar_engineered_dataset_json(
    dataset: EngineeredDataset,
    destino: Path | str,
) -> Path:
    """
    Exporta o dataset transformado em JSON.
    """

    caminho = Path(
        destino,
    )

    _garantir_diretorio(
        caminho,
    )

    caminho.write_text(
        json.dumps(
            dataset.to_dict(),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return caminho


def obter_resumo_feature_engineering(
    dataset: EngineeredDataset,
) -> dict[str, Any]:
    """
    Gera um resumo do dataset transformado.
    """

    quantidade_one_hot = sum(
        len(categorias)
        for categorias in (
            dataset.schema
            .categorias_por_feature
            .values()
        )
    )

    return {
        "feature_engineering_version": (
            dataset.schema.version
        ),
        "target_name": (
            dataset.schema.target_name
        ),
        "total_amostras": len(
            dataset.samples,
        ),
        "features_numericas_originais": len(
            dataset.schema
            .features_numericas_originais
        ),
        "features_categoricas_originais": len(
            dataset.schema
            .features_categoricas_originais
        ),
        "features_derivadas": len(
            dataset.schema
            .features_derivadas
        ),
        "features_one_hot": (
            quantidade_one_hot
        ),
        "total_colunas_finais": len(
            dataset.schema.colunas_finais,
        ),
    }