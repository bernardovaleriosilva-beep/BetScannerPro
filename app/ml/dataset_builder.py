from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Literal

from app.ml.feature_store import (
    FEATURE_STORE_PATH,
    listar_feature_records,
)


TargetName = Literal[
    "sobreviveu",
    "resultado_observado",
    "tempo_vida_real_minutos",
    "lucro_final_percentual",
]


FEATURES_NUMERICAS_PADRAO = [
    "lucro_percentual",
    "investimento_total",
    "retorno_garantido",
    "lucro_estimado",
    "soma_probabilidades",
    "opportunity_score",
    "opportunity_intelligence_score",
    "surebet_intelligence_score",
    "decision_score",
    "ai_recommendation_score",
    "prediction_score",
    "survival_probability",
    "disappearance_probability",
    "improvement_probability",
    "estimated_lifetime_minutes",
    "quantidade_mudancas",
    "total_odds",
    "tendencias_subindo",
    "tendencias_caindo",
    "tendencias_estaveis",
    "tendencias_indefinidas",
    "odds_em_alerta",
    "quantidade_casas",
    "confianca_media_previsoes_odds",
]

FEATURES_CATEGORICAS_PADRAO = [
    "esporte",
    "campeonato",
    "mercado",
    "status",
    "decision_action",
    "ai_recommendation_action",
    "prediction_action",
    "prediction_confidence",
    "prediction_market_direction",
    "tendencia",
    "volatilidade",
]

CAMPOS_CONTEXTO_PADRAO = [
    "feature_store_version",
    "registrado_em",
    "surebet_id",
    "jogo_id",
    "casas_utilizadas",
    "ativa",
]


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte valores numéricos com segurança.
    """

    try:
        numero = float(valor)

        if numero != numero:
            return padrao

        if numero in {
            float("inf"),
            float("-inf"),
        }:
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
    Converte valores inteiros com segurança.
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
    padrao: str = "SEM_DADOS",
) -> str:
    """
    Normaliza valores textuais.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte diferentes representações em booleano.
    """

    if isinstance(
        valor,
        bool,
    ):
        return valor

    if isinstance(
        valor,
        str,
    ):
        return (
            valor.strip().lower()
            in {
                "1",
                "true",
                "sim",
                "yes",
                "ativo",
            }
        )

    return bool(valor)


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


def _garantir_diretorio(
    caminho: Path,
) -> None:
    """
    Cria o diretório pai de um arquivo.
    """

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True,
    )


def _target_disponivel(
    registro: dict[str, Any],
    target: TargetName,
) -> bool:
    """
    Verifica se a amostra possui o alvo solicitado.
    """

    if target == "sobreviveu":
        return (
            registro.get(
                "sobreviveu",
            )
            is not None
        )

    if target == "resultado_observado":
        valor = registro.get(
            "resultado_observado",
        )

        return bool(
            str(
                valor or "",
            ).strip()
        )

    if target == "tempo_vida_real_minutos":
        return (
            registro.get(
                "tempo_vida_real_minutos",
            )
            is not None
        )

    if target == "lucro_final_percentual":
        return (
            registro.get(
                "lucro_final_percentual",
            )
            is not None
        )

    return False


def _normalizar_target(
    registro: dict[str, Any],
    target: TargetName,
) -> bool | float | str | None:
    """
    Normaliza o valor alvo da amostra.
    """

    valor = registro.get(
        target,
    )

    if valor is None:
        return None

    if target == "sobreviveu":
        return _normalizar_booleano(
            valor,
        )

    if target in {
        "tempo_vida_real_minutos",
        "lucro_final_percentual",
    }:
        return _normalizar_numero(
            valor,
        )

    return _normalizar_texto(
        valor,
        "",
    )


def _normalizar_feature(
    nome: str,
    valor: Any,
) -> Any:
    """
    Normaliza uma feature conforme seu tipo.
    """

    if nome in FEATURES_NUMERICAS_PADRAO:
        return _normalizar_numero(
            valor,
        )

    if nome in FEATURES_CATEGORICAS_PADRAO:
        return _normalizar_texto(
            valor,
        ).upper()

    if nome in {
        "surebet_id",
        "jogo_id",
    }:
        if valor is None:
            return None

        return _normalizar_inteiro(
            valor,
        )

    if nome == "ativa":
        return _normalizar_booleano(
            valor,
        )

    if nome == "casas_utilizadas":
        return [
            _normalizar_texto(
                item,
                "",
            )
            for item in _normalizar_lista(
                valor,
            )
            if _normalizar_texto(
                item,
                "",
            )
        ]

    return valor


@dataclass(slots=True)
class DatasetSample:
    """
    Representa uma amostra pronta para uso
    em treinamento ou validação.
    """

    features: dict[str, Any]
    target: bool | float | str
    contexto: dict[str, Any]


@dataclass(slots=True)
class DatasetResult:
    """
    Resultado consolidado da construção do dataset.
    """

    target_name: str
    total_registros_lidos: int
    total_amostras_validas: int
    total_amostras_descartadas: int
    features_numericas: list[str]
    features_categoricas: list[str]
    campos_contexto: list[str]
    samples: list[DatasetSample]

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o dataset para dicionário serializável.
        """

        return {
            "target_name": self.target_name,
            "total_registros_lidos": (
                self.total_registros_lidos
            ),
            "total_amostras_validas": (
                self.total_amostras_validas
            ),
            "total_amostras_descartadas": (
                self.total_amostras_descartadas
            ),
            "features_numericas": (
                self.features_numericas
            ),
            "features_categoricas": (
                self.features_categoricas
            ),
            "campos_contexto": (
                self.campos_contexto
            ),
            "samples": [
                {
                    "features": sample.features,
                    "target": sample.target,
                    "contexto": sample.contexto,
                }
                for sample in self.samples
            ],
        }


def filtrar_registros_validos(
    registros: Iterable[
        dict[str, Any]
    ],
    *,
    target: TargetName = "sobreviveu",
    somente_ativos: bool | None = None,
    mercados: set[str] | None = None,
    esportes: set[str] | None = None,
    campeonatos: set[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Filtra registros com base no alvo e em critérios
    opcionais de contexto.
    """

    mercados_normalizados = (
        {
            _normalizar_texto(
                item,
            ).upper()
            for item in mercados
        }
        if mercados
        else None
    )

    esportes_normalizados = (
        {
            _normalizar_texto(
                item,
            ).upper()
            for item in esportes
        }
        if esportes
        else None
    )

    campeonatos_normalizados = (
        {
            _normalizar_texto(
                item,
            ).upper()
            for item in campeonatos
        }
        if campeonatos
        else None
    )

    registros_validos: list[
        dict[str, Any]
    ] = []

    for registro in registros:
        if not isinstance(
            registro,
            dict,
        ):
            continue

        if not _target_disponivel(
            registro,
            target,
        ):
            continue

        if somente_ativos is not None:
            ativo = _normalizar_booleano(
                registro.get(
                    "ativa",
                    False,
                )
            )

            if ativo != somente_ativos:
                continue

        mercado = _normalizar_texto(
            registro.get(
                "mercado",
            ),
        ).upper()

        esporte = _normalizar_texto(
            registro.get(
                "esporte",
            ),
        ).upper()

        campeonato = _normalizar_texto(
            registro.get(
                "campeonato",
            ),
        ).upper()

        if (
            mercados_normalizados
            and mercado
            not in mercados_normalizados
        ):
            continue

        if (
            esportes_normalizados
            and esporte
            not in esportes_normalizados
        ):
            continue

        if (
            campeonatos_normalizados
            and campeonato
            not in campeonatos_normalizados
        ):
            continue

        registros_validos.append(
            registro,
        )

    return registros_validos


def construir_amostra(
    registro: dict[str, Any],
    *,
    target: TargetName,
    features_numericas: list[str],
    features_categoricas: list[str],
    campos_contexto: list[str],
) -> DatasetSample | None:
    """
    Converte um registro bruto em uma amostra
    estruturada para Machine Learning.
    """

    if not isinstance(
        registro,
        dict,
    ):
        return None

    valor_target = _normalizar_target(
        registro,
        target,
    )

    if valor_target is None:
        return None

    features: dict[str, Any] = {}

    for nome in features_numericas:
        features[nome] = _normalizar_feature(
            nome,
            registro.get(
                nome,
            ),
        )

    for nome in features_categoricas:
        features[nome] = _normalizar_feature(
            nome,
            registro.get(
                nome,
            ),
        )

    contexto: dict[str, Any] = {}

    for nome in campos_contexto:
        contexto[nome] = _normalizar_feature(
            nome,
            registro.get(
                nome,
            ),
        )

    return DatasetSample(
        features=features,
        target=valor_target,
        contexto=contexto,
    )


def construir_dataset(
    *,
    origem: Path | str = FEATURE_STORE_PATH,
    target: TargetName = "sobreviveu",
    features_numericas: list[str] | None = None,
    features_categoricas: list[str] | None = None,
    campos_contexto: list[str] | None = None,
    somente_ativos: bool | None = None,
    mercados: set[str] | None = None,
    esportes: set[str] | None = None,
    campeonatos: set[str] | None = None,
    limite: int | None = None,
) -> DatasetResult:
    """
    Lê o Feature Store e gera um dataset pronto
    para etapas posteriores de engenharia de features.

    Amostras sem o alvo solicitado são descartadas.
    """

    registros = listar_feature_records(
        caminho=origem,
        limite=limite,
    )

    numericas = (
        list(
            features_numericas,
        )
        if features_numericas
        is not None
        else list(
            FEATURES_NUMERICAS_PADRAO,
        )
    )

    categoricas = (
        list(
            features_categoricas,
        )
        if features_categoricas
        is not None
        else list(
            FEATURES_CATEGORICAS_PADRAO,
        )
    )

    contexto = (
        list(
            campos_contexto,
        )
        if campos_contexto
        is not None
        else list(
            CAMPOS_CONTEXTO_PADRAO,
        )
    )

    registros_validos = (
        filtrar_registros_validos(
            registros,
            target=target,
            somente_ativos=somente_ativos,
            mercados=mercados,
            esportes=esportes,
            campeonatos=campeonatos,
        )
    )

    samples: list[
        DatasetSample
    ] = []

    for registro in registros_validos:
        sample = construir_amostra(
            registro,
            target=target,
            features_numericas=numericas,
            features_categoricas=categoricas,
            campos_contexto=contexto,
        )

        if sample is not None:
            samples.append(
                sample,
            )

    return DatasetResult(
        target_name=target,
        total_registros_lidos=len(
            registros,
        ),
        total_amostras_validas=len(
            samples,
        ),
        total_amostras_descartadas=(
            len(registros)
            - len(samples)
        ),
        features_numericas=numericas,
        features_categoricas=categoricas,
        campos_contexto=contexto,
        samples=samples,
    )


def exportar_dataset_json(
    dataset: DatasetResult,
    destino: Path | str,
) -> Path:
    """
    Exporta o dataset completo em JSON.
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


def exportar_dataset_jsonl(
    dataset: DatasetResult,
    destino: Path | str,
) -> Path:
    """
    Exporta uma amostra por linha em JSON Lines.
    """

    caminho = Path(
        destino,
    )

    _garantir_diretorio(
        caminho,
    )

    with caminho.open(
        "w",
        encoding="utf-8",
    ) as arquivo:
        for sample in dataset.samples:
            registro = {
                **sample.contexto,
                **sample.features,
                dataset.target_name: (
                    sample.target
                ),
            }

            arquivo.write(
                json.dumps(
                    registro,
                    ensure_ascii=False,
                    separators=(
                        ",",
                        ":",
                    ),
                )
            )

            arquivo.write(
                "\n",
            )

    return caminho


def exportar_dataset_csv(
    dataset: DatasetResult,
    destino: Path | str,
) -> Path:
    """
    Exporta o dataset em formato tabular CSV.
    """

    caminho = Path(
        destino,
    )

    _garantir_diretorio(
        caminho,
    )

    colunas = [
        *dataset.campos_contexto,
        *dataset.features_numericas,
        *dataset.features_categoricas,
        dataset.target_name,
    ]

    with caminho.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=colunas,
        )

        escritor.writeheader()

        for sample in dataset.samples:
            linha = {
                **sample.contexto,
                **sample.features,
                dataset.target_name: (
                    sample.target
                ),
            }

            for coluna, valor in list(
                linha.items(),
            ):
                if isinstance(
                    valor,
                    (
                        list,
                        dict,
                    ),
                ):
                    linha[coluna] = json.dumps(
                        valor,
                        ensure_ascii=False,
                    )

            escritor.writerow(
                {
                    coluna: linha.get(
                        coluna,
                    )
                    for coluna in colunas
                }
            )

    return caminho


def obter_matriz_features(
    dataset: DatasetResult,
) -> tuple[
    list[dict[str, Any]],
    list[bool | float | str],
]:
    """
    Retorna X e y em formato independente
    de bibliotecas de Machine Learning.
    """

    features = [
        dict(
            sample.features,
        )
        for sample in dataset.samples
    ]

    targets = [
        sample.target
        for sample in dataset.samples
    ]

    return (
        features,
        targets,
    )


def obter_resumo_dataset(
    dataset: DatasetResult,
) -> dict[str, Any]:
    """
    Gera informações resumidas do dataset.
    """

    distribuicao_target: dict[
        str,
        int,
    ] = {}

    for sample in dataset.samples:
        chave = str(
            sample.target,
        )

        distribuicao_target[chave] = (
            distribuicao_target.get(
                chave,
                0,
            )
            + 1
        )

    return {
        "target_name": (
            dataset.target_name
        ),
        "total_registros_lidos": (
            dataset.total_registros_lidos
        ),
        "total_amostras_validas": (
            dataset.total_amostras_validas
        ),
        "total_amostras_descartadas": (
            dataset.total_amostras_descartadas
        ),
        "quantidade_features_numericas": len(
            dataset.features_numericas,
        ),
        "quantidade_features_categoricas": len(
            dataset.features_categoricas,
        ),
        "distribuicao_target": (
            distribuicao_target
        ),
    }