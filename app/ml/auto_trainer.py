from __future__ import annotations

import json
import logging
import math
import os
import shutil
import threading
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.ml.dataset_builder import (
    DatasetResult,
    construir_dataset,
    obter_resumo_dataset,
)
from app.ml.trainer import (
    DEFAULT_METADATA_PATH,
    DEFAULT_MODEL_PATH,
    DEFAULT_SCHEMA_PATH,
    TrainingConfiguration,
    carregar_metadata,
    treinar_modelo,
)


LOGGER = logging.getLogger(__name__)

AUTO_TRAINER_VERSION = "1.0.0"

AUTO_TRAINER_LOCK = threading.Lock()

AUTO_TRAINER_STATE_PATH = Path(
    os.getenv(
        "ML_AUTO_TRAINER_STATE_PATH",
        "data/ml/auto_trainer_state.json",
    )
)

AUTO_TRAINER_TEMP_DIRECTORY = Path(
    os.getenv(
        "ML_AUTO_TRAINER_TEMP_DIRECTORY",
        "data/ml/models/temp",
    )
)

DEFAULT_MINIMUM_SAMPLES = int(
    os.getenv(
        "ML_AUTO_TRAINER_MINIMUM_SAMPLES",
        "200",
    )
)

DEFAULT_MINIMUM_SAMPLES_PER_CLASS = int(
    os.getenv(
        "ML_AUTO_TRAINER_MINIMUM_PER_CLASS",
        "20",
    )
)

DEFAULT_MINIMUM_NEW_SAMPLES = int(
    os.getenv(
        "ML_AUTO_TRAINER_MINIMUM_NEW_SAMPLES",
        "50",
    )
)

DEFAULT_MINIMUM_F1_IMPROVEMENT = float(
    os.getenv(
        "ML_AUTO_TRAINER_MINIMUM_F1_IMPROVEMENT",
        "0.001",
    )
)

DEFAULT_MODEL_TYPE = os.getenv(
    "ML_AUTO_TRAINER_MODEL_TYPE",
    "random_forest",
)


def _agora_utc() -> datetime:
    """
    Retorna o momento atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    )


def _agora_iso() -> str:
    """
    Retorna a data atual em formato ISO.
    """

    return _agora_utc().isoformat()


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
    padrao: str = "SEM_DADOS",
) -> str:
    """
    Normaliza valores textuais.
    """

    texto = str(
        valor or "",
    ).strip()

    return texto or padrao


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


def _criar_estado_inicial() -> dict[str, Any]:
    """
    Cria o estado inicial do Auto Trainer.
    """

    return {
        "auto_trainer_version": (
            AUTO_TRAINER_VERSION
        ),
        "ultimo_status": (
            "NUNCA_EXECUTADO"
        ),
        "ultima_verificacao_em": None,
        "ultimo_treinamento_em": None,
        "total_amostras_ultimo_treino": 0,
        "melhor_f1_score": None,
        "melhor_roc_auc": None,
        "modelo_atual": None,
        "tentativas_treinamento": 0,
        "treinamentos_concluidos": 0,
        "treinamentos_rejeitados": 0,
        "erros": 0,
    }


def carregar_estado_auto_trainer(
    *,
    caminho: Path | str = (
        AUTO_TRAINER_STATE_PATH
    ),
) -> dict[str, Any]:
    """
    Carrega o estado persistido do Auto Trainer.
    """

    origem = Path(
        caminho,
    )

    if not origem.exists():
        return _criar_estado_inicial()

    try:
        dados = json.loads(
            origem.read_text(
                encoding="utf-8",
            )
        )
    except (
        OSError,
        json.JSONDecodeError,
    ):
        LOGGER.exception(
            "Não foi possível carregar o estado "
            "do Auto Trainer."
        )

        return _criar_estado_inicial()

    if not isinstance(
        dados,
        dict,
    ):
        return _criar_estado_inicial()

    estado = _criar_estado_inicial()
    estado.update(
        dados,
    )

    return estado


def salvar_estado_auto_trainer(
    estado: dict[str, Any],
    *,
    caminho: Path | str = (
        AUTO_TRAINER_STATE_PATH
    ),
) -> Path:
    """
    Salva o estado do Auto Trainer de forma atômica.
    """

    destino = Path(
        caminho,
    )

    _garantir_diretorio(
        destino,
    )

    estado[
        "auto_trainer_version"
    ] = AUTO_TRAINER_VERSION

    temporario = destino.with_suffix(
        destino.suffix + ".tmp",
    )

    temporario.write_text(
        json.dumps(
            estado,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )

    temporario.replace(
        destino,
    )

    return destino


def _obter_distribuicao_binaria(
    dataset: DatasetResult,
) -> dict[str, int]:
    """
    Conta exemplos positivos e negativos.
    """

    positivos = 0
    negativos = 0

    for sample in dataset.samples:
        valor = sample.target

        if isinstance(
            valor,
            bool,
        ):
            positivo = valor

        elif isinstance(
            valor,
            str,
        ):
            positivo = (
                valor.strip().lower()
                in {
                    "1",
                    "true",
                    "sim",
                    "yes",
                    "sobreviveu",
                    "ativo",
                }
            )

        else:
            positivo = (
                _normalizar_numero(
                    valor,
                )
                >= 0.5
            )

        if positivo:
            positivos += 1
        else:
            negativos += 1

    return {
        "positivos": positivos,
        "negativos": negativos,
    }


def _validar_prontidao_dataset(
    dataset: DatasetResult,
    *,
    minimo_amostras: int,
    minimo_por_classe: int,
) -> dict[str, Any]:
    """
    Verifica se o dataset pode ser treinado.
    """

    total = len(
        dataset.samples,
    )

    distribuicao = (
        _obter_distribuicao_binaria(
            dataset,
        )
    )

    positivos = distribuicao[
        "positivos"
    ]

    negativos = distribuicao[
        "negativos"
    ]

    motivos: list[str] = []

    if total < minimo_amostras:
        motivos.append(
            "Quantidade total de amostras abaixo "
            "do mínimo configurado."
        )

    if positivos < minimo_por_classe:
        motivos.append(
            "Quantidade de exemplos positivos "
            "abaixo do mínimo configurado."
        )

    if negativos < minimo_por_classe:
        motivos.append(
            "Quantidade de exemplos negativos "
            "abaixo do mínimo configurado."
        )

    return {
        "pronto": not motivos,
        "total_amostras": total,
        "positivos": positivos,
        "negativos": negativos,
        "minimo_amostras": (
            minimo_amostras
        ),
        "minimo_por_classe": (
            minimo_por_classe
        ),
        "motivos": motivos,
    }


def _obter_training_result_metadata(
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrai o resultado principal dos metadados.
    """

    return _normalizar_objeto(
        metadata.get(
            "training_result",
        )
    )


def _obter_metricas_metadata(
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrai as métricas de um treinamento.
    """

    training_result = (
        _obter_training_result_metadata(
            metadata,
        )
    )

    return _normalizar_objeto(
        training_result.get(
            "metricas",
        )
    )


def _carregar_metricas_modelo_atual(
    metadata_path: Path | str,
) -> dict[str, Any]:
    """
    Carrega as métricas do modelo atualmente ativo.
    """

    caminho = Path(
        metadata_path,
    )

    if not caminho.exists():
        return {}

    try:
        metadata = carregar_metadata(
            caminho,
        )

        return _obter_metricas_metadata(
            metadata,
        )
    except Exception:
        LOGGER.exception(
            "Não foi possível carregar as métricas "
            "do modelo atual."
        )

        return {}


def _comparar_modelos(
    *,
    metricas_novas: dict[str, Any],
    metricas_atuais: dict[str, Any],
    melhoria_minima_f1: float,
) -> dict[str, Any]:
    """
    Decide se o novo modelo deve substituir o atual.

    O F1-score é o critério principal. ROC AUC e
    accuracy são utilizados como desempate.
    """

    if not metricas_atuais:
        return {
            "aprovar": True,
            "motivo": (
                "Nenhum modelo anterior disponível."
            ),
            "f1_novo": _normalizar_numero(
                metricas_novas.get(
                    "f1_score",
                )
            ),
            "f1_atual": None,
        }

    f1_novo = _normalizar_numero(
        metricas_novas.get(
            "f1_score",
        )
    )

    f1_atual = _normalizar_numero(
        metricas_atuais.get(
            "f1_score",
        )
    )

    diferenca_f1 = (
        f1_novo - f1_atual
    )

    if diferenca_f1 >= melhoria_minima_f1:
        return {
            "aprovar": True,
            "motivo": (
                "O novo modelo apresentou melhora "
                "no F1-score."
            ),
            "f1_novo": f1_novo,
            "f1_atual": f1_atual,
            "diferenca_f1": (
                diferenca_f1
            ),
        }

    if abs(
        diferenca_f1,
    ) <= melhoria_minima_f1:
        roc_novo = metricas_novas.get(
            "roc_auc",
        )

        roc_atual = metricas_atuais.get(
            "roc_auc",
        )

        if (
            roc_novo is not None
            and roc_atual is not None
            and _normalizar_numero(
                roc_novo,
            )
            > _normalizar_numero(
                roc_atual,
            )
        ):
            return {
                "aprovar": True,
                "motivo": (
                    "F1-score equivalente e ROC AUC "
                    "superior."
                ),
                "f1_novo": f1_novo,
                "f1_atual": f1_atual,
                "roc_auc_novo": (
                    roc_novo
                ),
                "roc_auc_atual": (
                    roc_atual
                ),
            }

        accuracy_nova = _normalizar_numero(
            metricas_novas.get(
                "accuracy",
            )
        )

        accuracy_atual = _normalizar_numero(
            metricas_atuais.get(
                "accuracy",
            )
        )

        if accuracy_nova > accuracy_atual:
            return {
                "aprovar": True,
                "motivo": (
                    "F1-score equivalente e accuracy "
                    "superior."
                ),
                "f1_novo": f1_novo,
                "f1_atual": f1_atual,
                "accuracy_nova": (
                    accuracy_nova
                ),
                "accuracy_atual": (
                    accuracy_atual
                ),
            }

    return {
        "aprovar": False,
        "motivo": (
            "O novo modelo não apresentou melhora "
            "suficiente em relação ao atual."
        ),
        "f1_novo": f1_novo,
        "f1_atual": f1_atual,
        "diferenca_f1": diferenca_f1,
    }


def _criar_caminhos_temporarios() -> dict[str, Path]:
    """
    Cria os caminhos temporários de treinamento.
    """

    identificador = (
        _agora_utc()
        .strftime(
            "%Y%m%dT%H%M%S%fZ",
        )
    )

    diretorio = (
        AUTO_TRAINER_TEMP_DIRECTORY
        / identificador
    )

    diretorio.mkdir(
        parents=True,
        exist_ok=True,
    )

    return {
        "diretorio": diretorio,
        "modelo": (
            diretorio
            / "model.pkl"
        ),
        "schema": (
            diretorio
            / "feature_schema.json"
        ),
        "metadata": (
            diretorio
            / "metadata.json"
        ),
    }


def _promover_artefato(
    origem: Path,
    destino: Path,
) -> None:
    """
    Copia um artefato validado e o promove de forma
    atômica para o caminho oficial.
    """

    if not origem.exists():
        raise FileNotFoundError(
            f"Artefato temporário não encontrado: "
            f"{origem}"
        )

    _garantir_diretorio(
        destino,
    )

    temporario_destino = (
        destino.with_suffix(
            destino.suffix + ".new",
        )
    )

    shutil.copy2(
        origem,
        temporario_destino,
    )

    temporario_destino.replace(
        destino,
    )


def _promover_modelo(
    *,
    caminhos_temporarios: dict[str, Path],
    model_path: Path | str,
    schema_path: Path | str,
    metadata_path: Path | str,
) -> None:
    """
    Promove modelo, schema e metadados validados.
    """

    _promover_artefato(
        caminhos_temporarios[
            "modelo"
        ],
        Path(
            model_path,
        ),
    )

    _promover_artefato(
        caminhos_temporarios[
            "schema"
        ],
        Path(
            schema_path,
        ),
    )

    _promover_artefato(
        caminhos_temporarios[
            "metadata"
        ],
        Path(
            metadata_path,
        ),
    )


def _limpar_temporarios(
    caminhos: dict[str, Path],
) -> None:
    """
    Remove os artefatos temporários.
    """

    diretorio = caminhos.get(
        "diretorio",
    )

    if (
        diretorio is not None
        and diretorio.exists()
    ):
        shutil.rmtree(
            diretorio,
            ignore_errors=True,
        )


def _criar_configuracao_treinamento(
    *,
    model_type: str,
    minimo_amostras: int,
) -> TrainingConfiguration:
    """
    Cria uma configuração compatível com o trainer.
    """

    if model_type not in {
        "random_forest",
        "gradient_boosting",
    }:
        raise ValueError(
            "Tipo de modelo inválido para o "
            "Auto Trainer."
        )

    return TrainingConfiguration(
        model_type=model_type,
        target_name="sobreviveu",
        test_size=0.25,
        random_state=42,
        n_estimators=(
            250
            if model_type
            == "random_forest"
            else 180
        ),
        max_depth=(
            12
            if model_type
            == "random_forest"
            else 3
        ),
        minimo_amostras=(
            minimo_amostras
        ),
    )


def executar_auto_trainer(
    *,
    dataset: DatasetResult | None = None,
    minimo_amostras: int = (
        DEFAULT_MINIMUM_SAMPLES
    ),
    minimo_por_classe: int = (
        DEFAULT_MINIMUM_SAMPLES_PER_CLASS
    ),
    minimo_novas_amostras: int = (
        DEFAULT_MINIMUM_NEW_SAMPLES
    ),
    melhoria_minima_f1: float = (
        DEFAULT_MINIMUM_F1_IMPROVEMENT
    ),
    model_type: str = (
        DEFAULT_MODEL_TYPE
    ),
    model_path: Path | str = (
        DEFAULT_MODEL_PATH
    ),
    schema_path: Path | str = (
        DEFAULT_SCHEMA_PATH
    ),
    metadata_path: Path | str = (
        DEFAULT_METADATA_PATH
    ),
    state_path: Path | str = (
        AUTO_TRAINER_STATE_PATH
    ),
    forcar: bool = False,
) -> dict[str, Any]:
    """
    Verifica o dataset e treina um novo modelo
    somente quando os critérios forem atendidos.

    O modelo atual só é substituído depois que o
    novo treinamento terminar corretamente e for
    aprovado na comparação de métricas.
    """

    with AUTO_TRAINER_LOCK:
        estado = carregar_estado_auto_trainer(
            caminho=state_path,
        )

        agora = _agora_iso()

        estado[
            "ultima_verificacao_em"
        ] = agora

        dataset_utilizado = (
            dataset
            if dataset is not None
            else construir_dataset(
                target="sobreviveu",
            )
        )

        resumo_dataset = (
            obter_resumo_dataset(
                dataset_utilizado,
            )
        )

        prontidao = (
            _validar_prontidao_dataset(
                dataset_utilizado,
                minimo_amostras=max(
                    2,
                    minimo_amostras,
                ),
                minimo_por_classe=max(
                    2,
                    minimo_por_classe,
                ),
            )
        )

        total_amostras = prontidao[
            "total_amostras"
        ]

        ultimo_total = max(
            0,
            _normalizar_inteiro(
                estado.get(
                    "total_amostras_ultimo_treino",
                    0,
                )
            ),
        )

        novas_amostras = max(
            0,
            total_amostras - ultimo_total,
        )

        if not prontidao["pronto"]:
            estado["ultimo_status"] = (
                "AGUARDANDO_DADOS"
            )

            salvar_estado_auto_trainer(
                estado,
                caminho=state_path,
            )

            return {
                "status": "AGUARDANDO_DADOS",
                "treinado": False,
                "modelo_promovido": False,
                "auto_trainer_version": (
                    AUTO_TRAINER_VERSION
                ),
                "dataset": resumo_dataset,
                "prontidao": prontidao,
                "novas_amostras": (
                    novas_amostras
                ),
                "mensagem": (
                    "O dataset ainda não atende aos "
                    "critérios mínimos."
                ),
            }

        if (
            not forcar
            and Path(
                model_path,
            ).exists()
            and novas_amostras
            < minimo_novas_amostras
        ):
            estado["ultimo_status"] = (
                "SEM_NOVOS_DADOS_SUFICIENTES"
            )

            salvar_estado_auto_trainer(
                estado,
                caminho=state_path,
            )

            return {
                "status": (
                    "SEM_NOVOS_DADOS_SUFICIENTES"
                ),
                "treinado": False,
                "modelo_promovido": False,
                "auto_trainer_version": (
                    AUTO_TRAINER_VERSION
                ),
                "dataset": resumo_dataset,
                "prontidao": prontidao,
                "novas_amostras": (
                    novas_amostras
                ),
                "minimo_novas_amostras": (
                    minimo_novas_amostras
                ),
                "mensagem": (
                    "Ainda não existem novas amostras "
                    "suficientes para retreinamento."
                ),
            }

        estado[
            "tentativas_treinamento"
        ] = (
            max(
                0,
                _normalizar_inteiro(
                    estado.get(
                        "tentativas_treinamento",
                        0,
                    )
                ),
            )
            + 1
        )

        caminhos_temporarios = (
            _criar_caminhos_temporarios()
        )

        try:
            configuracao = (
                _criar_configuracao_treinamento(
                    model_type=model_type,
                    minimo_amostras=max(
                        2,
                        minimo_amostras,
                    ),
                )
            )

            resultado_treino = (
                treinar_modelo(
                    dataset=dataset_utilizado,
                    configuracao=configuracao,
                    model_path=(
                        caminhos_temporarios[
                            "modelo"
                        ]
                    ),
                    schema_path=(
                        caminhos_temporarios[
                            "schema"
                        ]
                    ),
                    metadata_path=(
                        caminhos_temporarios[
                            "metadata"
                        ]
                    ),
                )
            )

            metricas_novas = (
                _normalizar_objeto(
                    resultado_treino.metricas,
                )
            )

            metricas_atuais = (
                _carregar_metricas_modelo_atual(
                    metadata_path,
                )
            )

            comparacao = _comparar_modelos(
                metricas_novas=(
                    metricas_novas
                ),
                metricas_atuais=(
                    metricas_atuais
                ),
                melhoria_minima_f1=max(
                    0.0,
                    melhoria_minima_f1,
                ),
            )

            if (
                comparacao["aprovar"]
                or forcar
            ):
                _promover_modelo(
                    caminhos_temporarios=(
                        caminhos_temporarios
                    ),
                    model_path=model_path,
                    schema_path=schema_path,
                    metadata_path=metadata_path,
                )

                estado[
                    "ultimo_status"
                ] = "MODELO_PROMOVIDO"

                estado[
                    "ultimo_treinamento_em"
                ] = resultado_treino.treinado_em

                estado[
                    "total_amostras_ultimo_treino"
                ] = total_amostras

                estado[
                    "melhor_f1_score"
                ] = metricas_novas.get(
                    "f1_score",
                )

                estado[
                    "melhor_roc_auc"
                ] = metricas_novas.get(
                    "roc_auc",
                )

                estado[
                    "modelo_atual"
                ] = {
                    "model_type": (
                        resultado_treino.model_type
                    ),
                    "treinado_em": (
                        resultado_treino.treinado_em
                    ),
                    "total_amostras": (
                        total_amostras
                    ),
                    "metricas": (
                        metricas_novas
                    ),
                }

                estado[
                    "treinamentos_concluidos"
                ] = (
                    max(
                        0,
                        _normalizar_inteiro(
                            estado.get(
                                "treinamentos_concluidos",
                                0,
                            )
                        ),
                    )
                    + 1
                )

                salvar_estado_auto_trainer(
                    estado,
                    caminho=state_path,
                )

                return {
                    "status": "MODELO_PROMOVIDO",
                    "treinado": True,
                    "modelo_promovido": True,
                    "auto_trainer_version": (
                        AUTO_TRAINER_VERSION
                    ),
                    "dataset": resumo_dataset,
                    "prontidao": prontidao,
                    "novas_amostras": (
                        novas_amostras
                    ),
                    "comparacao": comparacao,
                    "training_result": (
                        resultado_treino.to_dict()
                    ),
                    "mensagem": (
                        "O novo modelo foi treinado "
                        "e promovido com sucesso."
                    ),
                }

            estado[
                "ultimo_status"
            ] = "MODELO_REJEITADO"

            estado[
                "treinamentos_rejeitados"
            ] = (
                max(
                    0,
                    _normalizar_inteiro(
                        estado.get(
                            "treinamentos_rejeitados",
                            0,
                        )
                    ),
                )
                + 1
            )

            salvar_estado_auto_trainer(
                estado,
                caminho=state_path,
            )

            return {
                "status": "MODELO_REJEITADO",
                "treinado": True,
                "modelo_promovido": False,
                "auto_trainer_version": (
                    AUTO_TRAINER_VERSION
                ),
                "dataset": resumo_dataset,
                "prontidao": prontidao,
                "novas_amostras": (
                    novas_amostras
                ),
                "comparacao": comparacao,
                "training_result": (
                    resultado_treino.to_dict()
                ),
                "mensagem": (
                    "O novo modelo foi treinado, mas "
                    "não superou o modelo atual."
                ),
            }

        except Exception as erro:
            estado["ultimo_status"] = "ERRO"

            estado["erros"] = (
                max(
                    0,
                    _normalizar_inteiro(
                        estado.get(
                            "erros",
                            0,
                        )
                    ),
                )
                + 1
            )

            estado["ultimo_erro"] = str(
                erro,
            )

            salvar_estado_auto_trainer(
                estado,
                caminho=state_path,
            )

            raise

        finally:
            _limpar_temporarios(
                caminhos_temporarios,
            )


def executar_auto_trainer_seguro(
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Executa o Auto Trainer sem interromper o scanner
    em caso de falha.
    """

    try:
        return executar_auto_trainer(
            **kwargs,
        )

    except Exception as erro:
        LOGGER.exception(
            "Erro durante a execução do Auto Trainer."
        )

        return {
            "status": "ERRO",
            "treinado": False,
            "modelo_promovido": False,
            "auto_trainer_version": (
                AUTO_TRAINER_VERSION
            ),
            "erro": str(erro),
            "mensagem": (
                "O treinamento automático falhou, "
                "mas o scanner pode continuar."
            ),
        }


def obter_status_auto_trainer(
    *,
    state_path: Path | str = (
        AUTO_TRAINER_STATE_PATH
    ),
    model_path: Path | str = (
        DEFAULT_MODEL_PATH
    ),
    schema_path: Path | str = (
        DEFAULT_SCHEMA_PATH
    ),
    metadata_path: Path | str = (
        DEFAULT_METADATA_PATH
    ),
) -> dict[str, Any]:
    """
    Retorna o estado atual do Auto Trainer.
    """

    with AUTO_TRAINER_LOCK:
        estado = carregar_estado_auto_trainer(
            caminho=state_path,
        )

    modelo_existe = Path(
        model_path,
    ).exists()

    schema_existe = Path(
        schema_path,
    ).exists()

    metadata_existe = Path(
        metadata_path,
    ).exists()

    return {
        "auto_trainer_version": (
            AUTO_TRAINER_VERSION
        ),
        "disponivel": (
            modelo_existe
            and schema_existe
            and metadata_existe
        ),
        "configuracao": {
            "minimo_amostras": (
                DEFAULT_MINIMUM_SAMPLES
            ),
            "minimo_por_classe": (
                DEFAULT_MINIMUM_SAMPLES_PER_CLASS
            ),
            "minimo_novas_amostras": (
                DEFAULT_MINIMUM_NEW_SAMPLES
            ),
            "melhoria_minima_f1": (
                DEFAULT_MINIMUM_F1_IMPROVEMENT
            ),
            "model_type": (
                DEFAULT_MODEL_TYPE
            ),
        },
        "artefatos": {
            "modelo": {
                "existe": modelo_existe,
                "caminho": str(
                    model_path,
                ),
            },
            "schema": {
                "existe": schema_existe,
                "caminho": str(
                    schema_path,
                ),
            },
            "metadata": {
                "existe": metadata_existe,
                "caminho": str(
                    metadata_path,
                ),
            },
        },
        "estado": estado,
    }