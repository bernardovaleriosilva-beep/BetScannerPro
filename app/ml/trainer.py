from __future__ import annotations

import json
import pickle
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from app.ml.dataset_builder import (
    DatasetResult,
    TargetName,
    construir_dataset,
)
from app.ml.feature_engineering import (
    EngineeredDataset,
    FeatureSchema,
    obter_matriz_numerica,
    salvar_feature_schema,
    transformar_dataset,
)


ModelType = Literal[
    "random_forest",
    "gradient_boosting",
]

MODELS_DIRECTORY = Path(
    "data/ml/models",
)

DEFAULT_MODEL_PATH = (
    MODELS_DIRECTORY
    / "survival_model.pkl"
)

DEFAULT_SCHEMA_PATH = (
    MODELS_DIRECTORY
    / "survival_feature_schema.json"
)

DEFAULT_METADATA_PATH = (
    MODELS_DIRECTORY
    / "survival_model_metadata.json"
)

TRAINER_VERSION = "1.0.0"


def _agora_iso() -> str:
    """
    Retorna data e hora atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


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


def _normalizar_numero(
    valor: Any,
    padrao: float = 0.0,
) -> float:
    """
    Converte um valor em float com segurança.
    """

    try:
        numero = float(valor)

        if numero != numero:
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
    Converte um valor em inteiro com segurança.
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


def _importar_sklearn() -> dict[str, Any]:
    """
    Importa as dependências do scikit-learn.

    A importação é feita somente durante o
    treinamento para que os outros módulos de ML
    possam funcionar mesmo antes da instalação da
    biblioteca.
    """

    try:
        from sklearn.ensemble import (
            GradientBoostingClassifier,
            RandomForestClassifier,
        )
        from sklearn.metrics import (
            accuracy_score,
            confusion_matrix,
            f1_score,
            precision_score,
            recall_score,
            roc_auc_score,
        )
        from sklearn.model_selection import (
            train_test_split,
        )
    except ImportError as erro:
        raise RuntimeError(
            "O scikit-learn não está instalado. "
            "Execute: pip install scikit-learn"
        ) from erro

    return {
        "RandomForestClassifier": (
            RandomForestClassifier
        ),
        "GradientBoostingClassifier": (
            GradientBoostingClassifier
        ),
        "accuracy_score": accuracy_score,
        "precision_score": precision_score,
        "recall_score": recall_score,
        "f1_score": f1_score,
        "roc_auc_score": roc_auc_score,
        "confusion_matrix": confusion_matrix,
        "train_test_split": train_test_split,
    }


def _normalizar_target_binario(
    valor: Any,
) -> int:
    """
    Converte o alvo de sobrevivência em 0 ou 1.
    """

    if isinstance(
        valor,
        bool,
    ):
        return int(valor)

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
        }:
            return 1

        if texto in {
            "0",
            "false",
            "nao",
            "não",
            "no",
            "desapareceu",
            "inativo",
        }:
            return 0

    numero = _normalizar_numero(
        valor,
    )

    return 1 if numero >= 0.5 else 0


def _contar_classes(
    targets: list[int],
) -> dict[int, int]:
    """
    Conta a quantidade de amostras de cada classe.
    """

    distribuicao: dict[int, int] = {}

    for target in targets:
        distribuicao[target] = (
            distribuicao.get(
                target,
                0,
            )
            + 1
        )

    return distribuicao


def _validar_dataset(
    dataset: EngineeredDataset,
    targets: list[int],
    *,
    minimo_amostras: int,
) -> None:
    """
    Valida se o dataset possui dados suficientes
    para treinamento supervisionado.
    """

    total = len(
        dataset.samples,
    )

    if total < minimo_amostras:
        raise ValueError(
            "O dataset ainda não possui amostras "
            "suficientes para treinamento. "
            f"Necessárias: {minimo_amostras}. "
            f"Disponíveis: {total}."
        )

    distribuicao = _contar_classes(
        targets,
    )

    if len(distribuicao) < 2:
        raise ValueError(
            "O dataset precisa conter pelo menos "
            "duas classes no alvo 'sobreviveu'."
        )

    if min(
        distribuicao.values(),
    ) < 2:
        raise ValueError(
            "Cada classe precisa ter pelo menos "
            "duas amostras para divisão entre "
            "treino e validação."
        )


def _criar_modelo(
    model_type: ModelType,
    *,
    random_state: int,
    n_estimators: int,
    max_depth: int | None,
) -> Any:
    """
    Cria o algoritmo solicitado.
    """

    sklearn = _importar_sklearn()

    if model_type == "gradient_boosting":
        classe_modelo = sklearn[
            "GradientBoostingClassifier"
        ]

        return classe_modelo(
            random_state=random_state,
            n_estimators=n_estimators,
            max_depth=(
                max_depth
                if max_depth is not None
                else 3
            ),
        )

    classe_modelo = sklearn[
        "RandomForestClassifier"
    ]

    return classe_modelo(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        class_weight="balanced",
        n_jobs=-1,
    )


def _calcular_metricas(
    *,
    modelo: Any,
    features_validacao: list[list[float]],
    targets_validacao: list[int],
) -> dict[str, Any]:
    """
    Calcula as principais métricas de classificação.
    """

    sklearn = _importar_sklearn()

    previsoes = modelo.predict(
        features_validacao,
    )

    previsoes_lista = [
        _normalizar_inteiro(
            valor,
        )
        for valor in previsoes
    ]

    accuracy = sklearn[
        "accuracy_score"
    ](
        targets_validacao,
        previsoes_lista,
    )

    precision = sklearn[
        "precision_score"
    ](
        targets_validacao,
        previsoes_lista,
        zero_division=0,
    )

    recall = sklearn[
        "recall_score"
    ](
        targets_validacao,
        previsoes_lista,
        zero_division=0,
    )

    f1 = sklearn[
        "f1_score"
    ](
        targets_validacao,
        previsoes_lista,
        zero_division=0,
    )

    matriz_confusao = sklearn[
        "confusion_matrix"
    ](
        targets_validacao,
        previsoes_lista,
        labels=[
            0,
            1,
        ],
    )

    roc_auc: float | None = None

    if (
        len(
            set(
                targets_validacao,
            )
        )
        >= 2
        and hasattr(
            modelo,
            "predict_proba",
        )
    ):
        probabilidades = (
            modelo.predict_proba(
                features_validacao,
            )
        )

        if len(
            probabilidades[0],
        ) >= 2:
            roc_auc = _normalizar_numero(
                sklearn[
                    "roc_auc_score"
                ](
                    targets_validacao,
                    probabilidades[
                        :,
                        1
                    ],
                )
            )

    return {
        "accuracy": round(
            _normalizar_numero(
                accuracy,
            ),
            6,
        ),
        "precision": round(
            _normalizar_numero(
                precision,
            ),
            6,
        ),
        "recall": round(
            _normalizar_numero(
                recall,
            ),
            6,
        ),
        "f1_score": round(
            _normalizar_numero(
                f1,
            ),
            6,
        ),
        "roc_auc": (
            round(
                roc_auc,
                6,
            )
            if roc_auc is not None
            else None
        ),
        "confusion_matrix": (
            matriz_confusao.tolist()
        ),
        "total_validacao": len(
            targets_validacao,
        ),
        "positivos_validacao": sum(
            targets_validacao,
        ),
        "negativos_validacao": (
            len(
                targets_validacao,
            )
            - sum(
                targets_validacao,
            )
        ),
    }


def _obter_importancia_features(
    modelo: Any,
    colunas: list[str],
    *,
    limite: int = 30,
) -> list[dict[str, Any]]:
    """
    Retorna as features mais relevantes quando
    o modelo fornece feature_importances_.
    """

    importancias = getattr(
        modelo,
        "feature_importances_",
        None,
    )

    if importancias is None:
        return []

    pares = [
        {
            "feature": coluna,
            "importance": round(
                _normalizar_numero(
                    importancia,
                ),
                8,
            ),
        }
        for coluna, importancia
        in zip(
            colunas,
            importancias,
        )
    ]

    pares.sort(
        key=lambda item: item[
            "importance"
        ],
        reverse=True,
    )

    return pares[
        :max(
            0,
            limite,
        )
    ]


@dataclass(slots=True)
class TrainingConfiguration:
    """
    Configuração utilizada no treinamento.
    """

    model_type: ModelType = (
        "random_forest"
    )

    target_name: TargetName = (
        "sobreviveu"
    )

    test_size: float = 0.25
    random_state: int = 42

    n_estimators: int = 250
    max_depth: int | None = 12

    minimo_amostras: int = 10


@dataclass(slots=True)
class TrainingResult:
    """
    Resultado completo do treinamento.
    """

    status: str
    trainer_version: str
    treinado_em: str

    model_type: str
    target_name: str

    total_amostras: int
    total_treino: int
    total_validacao: int

    distribuicao_total: dict[str, int]
    distribuicao_treino: dict[str, int]
    distribuicao_validacao: dict[str, int]

    quantidade_features: int
    metricas: dict[str, Any]

    feature_importance: list[
        dict[str, Any]
    ]

    model_path: str
    schema_path: str
    metadata_path: str

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o resultado em dicionário.
        """

        return asdict(
            self,
        )


def salvar_modelo(
    modelo: Any,
    destino: Path | str,
) -> Path:
    """
    Serializa o modelo treinado com pickle.
    """

    caminho = Path(
        destino,
    )

    _garantir_diretorio(
        caminho,
    )

    with caminho.open(
        "wb",
    ) as arquivo:
        pickle.dump(
            modelo,
            arquivo,
            protocol=pickle.HIGHEST_PROTOCOL,
        )

    return caminho


def carregar_modelo(
    origem: Path | str,
) -> Any:
    """
    Carrega um modelo previamente treinado.
    """

    caminho = Path(
        origem,
    )

    if not caminho.exists():
        raise FileNotFoundError(
            "Modelo não encontrado: "
            f"{caminho}"
        )

    with caminho.open(
        "rb",
    ) as arquivo:
        return pickle.load(
            arquivo,
        )


def salvar_metadata(
    dados: dict[str, Any],
    destino: Path | str,
) -> Path:
    """
    Salva os metadados do treinamento.
    """

    caminho = Path(
        destino,
    )

    _garantir_diretorio(
        caminho,
    )

    caminho.write_text(
        json.dumps(
            dados,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return caminho


def carregar_metadata(
    origem: Path | str,
) -> dict[str, Any]:
    """
    Carrega os metadados de um treinamento.
    """

    caminho = Path(
        origem,
    )

    if not caminho.exists():
        raise FileNotFoundError(
            "Metadados não encontrados: "
            f"{caminho}"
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
            "O arquivo de metadados possui "
            "formato inválido."
        )

    return dados


def treinar_modelo(
    *,
    dataset: DatasetResult | None = None,
    schema: FeatureSchema | None = None,
    configuracao: (
        TrainingConfiguration | None
    ) = None,
    model_path: Path | str = (
        DEFAULT_MODEL_PATH
    ),
    schema_path: Path | str = (
        DEFAULT_SCHEMA_PATH
    ),
    metadata_path: Path | str = (
        DEFAULT_METADATA_PATH
    ),
) -> TrainingResult:
    """
    Treina e salva um modelo supervisionado para
    prever a sobrevivência das surebets.

    O modelo só deve ser treinado com amostras que
    já possuam resultado observado.
    """

    config = (
        configuracao
        if configuracao is not None
        else TrainingConfiguration()
    )

    dataset_bruto = (
        dataset
        if dataset is not None
        else construir_dataset(
            target=config.target_name,
        )
    )

    dataset_transformado = (
        transformar_dataset(
            dataset_bruto,
            schema=schema,
        )
    )

    matriz, targets_brutos, colunas = (
        obter_matriz_numerica(
            dataset_transformado,
        )
    )

    if config.target_name != "sobreviveu":
        raise ValueError(
            "Esta primeira versão do trainer "
            "suporta somente o alvo "
            "'sobreviveu'."
        )

    targets = [
        _normalizar_target_binario(
            valor,
        )
        for valor in targets_brutos
    ]

    _validar_dataset(
        dataset_transformado,
        targets,
        minimo_amostras=(
            config.minimo_amostras
        ),
    )

    sklearn = _importar_sklearn()

    distribuicao_total = (
        _contar_classes(
            targets,
        )
    )

    menor_classe = min(
        distribuicao_total.values(),
    )

    usar_estratificacao = (
        menor_classe >= 2
    )

    (
        features_treino,
        features_validacao,
        targets_treino,
        targets_validacao,
    ) = sklearn[
        "train_test_split"
    ](
        matriz,
        targets,
        test_size=config.test_size,
        random_state=(
            config.random_state
        ),
        stratify=(
            targets
            if usar_estratificacao
            else None
        ),
    )

    modelo = _criar_modelo(
        config.model_type,
        random_state=(
            config.random_state
        ),
        n_estimators=(
            config.n_estimators
        ),
        max_depth=(
            config.max_depth
        ),
    )

    modelo.fit(
        features_treino,
        targets_treino,
    )

    metricas = _calcular_metricas(
        modelo=modelo,
        features_validacao=(
            features_validacao
        ),
        targets_validacao=(
            targets_validacao
        ),
    )

    importancias = (
        _obter_importancia_features(
            modelo,
            colunas,
        )
    )

    caminho_modelo = salvar_modelo(
        modelo,
        model_path,
    )

    caminho_schema = (
        salvar_feature_schema(
            dataset_transformado.schema,
            schema_path,
        )
    )

    distribuicao_treino = (
        _contar_classes(
            targets_treino,
        )
    )

    distribuicao_validacao = (
        _contar_classes(
            targets_validacao,
        )
    )

    resultado = TrainingResult(
        status="OK",
        trainer_version=(
            TRAINER_VERSION
        ),
        treinado_em=_agora_iso(),
        model_type=(
            config.model_type
        ),
        target_name=(
            config.target_name
        ),
        total_amostras=len(
            targets,
        ),
        total_treino=len(
            targets_treino,
        ),
        total_validacao=len(
            targets_validacao,
        ),
        distribuicao_total={
            str(chave): valor
            for chave, valor
            in distribuicao_total.items()
        },
        distribuicao_treino={
            str(chave): valor
            for chave, valor
            in distribuicao_treino.items()
        },
        distribuicao_validacao={
            str(chave): valor
            for chave, valor
            in distribuicao_validacao.items()
        },
        quantidade_features=len(
            colunas,
        ),
        metricas=metricas,
        feature_importance=(
            importancias
        ),
        model_path=str(
            caminho_modelo,
        ),
        schema_path=str(
            caminho_schema,
        ),
        metadata_path=str(
            Path(
                metadata_path,
            )
        ),
    )

    salvar_metadata(
        {
            "training_result": (
                resultado.to_dict()
            ),
            "training_configuration": (
                asdict(
                    config,
                )
            ),
            "feature_schema": (
                dataset_transformado
                .schema
                .to_dict()
            ),
        },
        metadata_path,
    )

    return resultado


def treinar_random_forest(
    *,
    dataset: DatasetResult | None = None,
    minimo_amostras: int = 10,
) -> TrainingResult:
    """
    Atalho para treinamento com Random Forest.
    """

    configuracao = (
        TrainingConfiguration(
            model_type=(
                "random_forest"
            ),
            minimo_amostras=(
                minimo_amostras
            ),
        )
    )

    return treinar_modelo(
        dataset=dataset,
        configuracao=configuracao,
    )


def treinar_gradient_boosting(
    *,
    dataset: DatasetResult | None = None,
    minimo_amostras: int = 10,
) -> TrainingResult:
    """
    Atalho para treinamento com Gradient Boosting.
    """

    configuracao = (
        TrainingConfiguration(
            model_type=(
                "gradient_boosting"
            ),
            minimo_amostras=(
                minimo_amostras
            ),
            n_estimators=180,
            max_depth=3,
        )
    )

    return treinar_modelo(
        dataset=dataset,
        configuracao=configuracao,
    )