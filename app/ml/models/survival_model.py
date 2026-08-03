from __future__ import annotations

import json
import logging
import math
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split


LOGGER = logging.getLogger(__name__)

SURVIVAL_MODEL_VERSION = "1.0.0"

DEFAULT_MODEL_PATH = Path(
    "data/ml/models/survival_model.joblib"
)

DEFAULT_METADATA_PATH = Path(
    "data/ml/models/survival_model_metadata.json"
)

STATUS_OK = "OK"
STATUS_AGUARDANDO_DADOS = "AGUARDANDO_DADOS"
STATUS_ERRO = "ERRO"


@dataclass(slots=True)
class SurvivalModelMetrics:
    """
    Métricas obtidas durante a validação do modelo.
    """

    accuracy: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    f1_score: float = 0.0
    roc_auc: float | None = None

    true_negatives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    true_positives: int = 0

    test_samples: int = 0

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SurvivalPrediction:
    """
    Resultado de uma previsão individual.
    """

    survived: bool
    survival_probability: float
    disappearance_probability: float
    confidence: str
    model_version: str

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return asdict(self)


def _agora_iso() -> str:
    """
    Retorna a data e hora atual em UTC.
    """

    return datetime.now(
        timezone.utc,
    ).isoformat()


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
        return int(float(valor))

    except (
        TypeError,
        ValueError,
    ):
        return padrao


def _normalizar_booleano(
    valor: Any,
) -> bool:
    """
    Converte diferentes formatos em booleano.
    """

    if isinstance(valor, bool):
        return valor

    if isinstance(valor, str):
        texto = valor.strip().lower()

        if texto in {
            "1",
            "true",
            "sim",
            "yes",
            "sobreviveu",
        }:
            return True

        if texto in {
            "0",
            "false",
            "nao",
            "não",
            "no",
            "desapareceu",
        }:
            return False

    return bool(valor)


def _limitar(
    valor: Any,
    minimo: float = 0.0,
    maximo: float = 100.0,
) -> float:
    """
    Mantém um valor dentro de um intervalo.
    """

    numero = _normalizar_numero(valor)

    return max(
        minimo,
        min(
            maximo,
            numero,
        ),
    )


def _arredondar(
    valor: Any,
    casas: int = 6,
) -> float:
    """
    Normaliza e arredonda um número.
    """

    return round(
        _normalizar_numero(valor),
        casas,
    )


def _classificar_confianca(
    probabilidade: float,
) -> str:
    """
    Classifica a confiança com base na distância
    da probabilidade para 50%.
    """

    probabilidade_limitada = _limitar(
        probabilidade,
    )

    distancia = abs(
        probabilidade_limitada - 50
    ) * 2

    if distancia >= 90:
        return "MUITO_ALTA"

    if distancia >= 70:
        return "ALTA"

    if distancia >= 45:
        return "MEDIA"

    if distancia >= 20:
        return "BAIXA"

    return "MUITO_BAIXA"


def _validar_matriz_features(
    X: Any,
) -> list[list[float]]:
    """
    Valida e normaliza a matriz de features.
    """

    if not isinstance(X, list):
        raise TypeError(
            "X deve ser uma lista de amostras."
        )

    if not X:
        raise ValueError(
            "X não possui amostras."
        )

    matriz: list[list[float]] = []
    tamanho_esperado: int | None = None

    for indice, amostra in enumerate(X):
        if not isinstance(
            amostra,
            (
                list,
                tuple,
            ),
        ):
            raise TypeError(
                f"A amostra {indice} não é um vetor."
            )

        vetor = [
            _normalizar_numero(
                valor,
                float("nan"),
            )
            for valor in amostra
        ]

        if any(
            not math.isfinite(valor)
            for valor in vetor
        ):
            raise ValueError(
                f"A amostra {indice} possui valor inválido."
            )

        if tamanho_esperado is None:
            tamanho_esperado = len(vetor)

        if len(vetor) != tamanho_esperado:
            raise ValueError(
                "As amostras possuem tamanhos diferentes."
            )

        matriz.append(vetor)

    if not tamanho_esperado:
        raise ValueError(
            "Os vetores de features estão vazios."
        )

    return matriz


def _validar_targets(
    y: Any,
    *,
    total_amostras: int,
) -> list[int]:
    """
    Valida os rótulos do dataset.
    """

    if not isinstance(y, list):
        raise TypeError(
            "y deve ser uma lista."
        )

    if len(y) != total_amostras:
        raise ValueError(
            "A quantidade de targets é diferente "
            "da quantidade de amostras."
        )

    targets = [
        1 if _normalizar_booleano(valor) else 0
        for valor in y
    ]

    if len(set(targets)) < 2:
        raise ValueError(
            "O dataset precisa possuir exemplos "
            "das duas classes."
        )

    return targets


def _extrair_dataset(
    dataset: Any,
) -> tuple[
    list[list[float]],
    list[int],
    list[str],
]:
    """
    Extrai X, y e nomes das features.

    Aceita:

    - dicionário com X e y;
    - DatasetResult produzido por app.ml.dataset_builder;
    - objetos compatíveis que possuam samples,
      features_numericas e features_categoricas.
    """

    if isinstance(
        dataset,
        dict,
    ):
        X = dataset.get(
            "X",
            dataset.get(
                "features",
                [],
            ),
        )

        y = dataset.get(
            "y",
            dataset.get(
                "target",
                dataset.get(
                    "targets",
                    [],
                ),
            ),
        )

        feature_names = dataset.get(
            "feature_names",
            dataset.get(
                "nomes_features",
                [],
            ),
        )

        matriz = _validar_matriz_features(
            X,
        )

        targets = _validar_targets(
            y,
            total_amostras=len(
                matriz,
            ),
        )

        if not isinstance(
            feature_names,
            list,
        ):
            feature_names = []

        nomes = [
            str(
                nome,
            )
            for nome in feature_names
        ]

        if (
            nomes
            and len(
                nomes,
            )
            != len(
                matriz[0],
            )
        ):
            nomes = []

        if not nomes:
            nomes = [
                f"feature_{indice}"
                for indice in range(
                    len(
                        matriz[0],
                    )
                )
            ]

        return (
            matriz,
            targets,
            nomes,
        )

    samples = getattr(
        dataset,
        "samples",
        None,
    )

    features_numericas = getattr(
        dataset,
        "features_numericas",
        None,
    )

    features_categoricas = getattr(
        dataset,
        "features_categoricas",
        None,
    )

    if not isinstance(
        samples,
        list,
    ):
        raise TypeError(
            "O dataset deve ser um dicionário "
            "ou um DatasetResult válido."
        )

    if not isinstance(
        features_numericas,
        list,
    ):
        features_numericas = []

    if not isinstance(
        features_categoricas,
        list,
    ):
        features_categoricas = []

    if not samples:
        raise ValueError(
            "O dataset não possui amostras."
        )

    categorias_por_feature: dict[
        str,
        list[str],
    ] = {}

    for nome in features_categoricas:
        valores: set[str] = set()

        for sample in samples:
            features = getattr(
                sample,
                "features",
                {},
            )

            if not isinstance(
                features,
                dict,
            ):
                continue

            valor = str(
                features.get(
                    nome,
                    "SEM_DADOS",
                )
                or "SEM_DADOS"
            ).strip().upper()

            valores.add(
                valor,
            )

        categorias_por_feature[
            str(
                nome,
            )
        ] = sorted(
            valores,
        )

    feature_names: list[str] = [
        str(
            nome,
        )
        for nome in features_numericas
    ]

    for nome in features_categoricas:
        categorias = categorias_por_feature.get(
            str(
                nome,
            ),
            [],
        )

        for categoria in categorias:
            feature_names.append(
                f"{nome}={categoria}"
            )

    X: list[list[float]] = []
    y: list[int] = []

    for indice, sample in enumerate(
        samples,
    ):
        features = getattr(
            sample,
            "features",
            None,
        )

        target = getattr(
            sample,
            "target",
            None,
        )

        if not isinstance(
            features,
            dict,
        ):
            raise ValueError(
                f"A amostra {indice} não possui "
                "um dicionário de features válido."
            )

        vetor: list[float] = []

        for nome in features_numericas:
            valor = _normalizar_numero(
                features.get(
                    nome,
                    0.0,
                ),
                float(
                    "nan",
                ),
            )

            if not math.isfinite(
                valor,
            ):
                raise ValueError(
                    f"A amostra {indice} possui "
                    f"valor numérico inválido em {nome}."
                )

            vetor.append(
                valor,
            )

        for nome in features_categoricas:
            valor_atual = str(
                features.get(
                    nome,
                    "SEM_DADOS",
                )
                or "SEM_DADOS"
            ).strip().upper()

            categorias = categorias_por_feature.get(
                str(
                    nome,
                ),
                [],
            )

            for categoria in categorias:
                vetor.append(
                    1.0
                    if valor_atual
                    == categoria
                    else 0.0
                )

        X.append(
            vetor,
        )

        y.append(
            1
            if _normalizar_booleano(
                target,
            )
            else 0
        )

    matriz = _validar_matriz_features(
        X,
    )

    targets = _validar_targets(
        y,
        total_amostras=len(
            matriz,
        ),
    )

    return (
        matriz,
        targets,
        feature_names,
    )


def _calcular_metricas(
    y_real: Sequence[int],
    y_previsto: Sequence[int],
    probabilidades: Sequence[float],
) -> SurvivalModelMetrics:
    """
    Calcula as métricas do conjunto de teste.
    """

    matriz_confusao = confusion_matrix(
        y_real,
        y_previsto,
        labels=[0, 1],
    )

    true_negatives = int(
        matriz_confusao[0][0]
    )

    false_positives = int(
        matriz_confusao[0][1]
    )

    false_negatives = int(
        matriz_confusao[1][0]
    )

    true_positives = int(
        matriz_confusao[1][1]
    )

    roc_auc: float | None = None

    try:
        if len(set(y_real)) >= 2:
            roc_auc = float(
                roc_auc_score(
                    y_real,
                    probabilidades,
                )
            )

    except ValueError:
        roc_auc = None

    return SurvivalModelMetrics(
        accuracy=_arredondar(
            accuracy_score(
                y_real,
                y_previsto,
            )
        ),
        precision=_arredondar(
            precision_score(
                y_real,
                y_previsto,
                zero_division=0,
            )
        ),
        recall=_arredondar(
            recall_score(
                y_real,
                y_previsto,
                zero_division=0,
            )
        ),
        f1_score=_arredondar(
            f1_score(
                y_real,
                y_previsto,
                zero_division=0,
            )
        ),
        roc_auc=(
            _arredondar(roc_auc)
            if roc_auc is not None
            else None
        ),
        true_negatives=true_negatives,
        false_positives=false_positives,
        false_negatives=false_negatives,
        true_positives=true_positives,
        test_samples=len(y_real),
    )


class SurvivalModel:
    """
    Modelo Random Forest responsável por prever se
    uma oportunidade sobreviverá.
    """

    version = SURVIVAL_MODEL_VERSION

    def __init__(
        self,
        *,
        n_estimators: int = 300,
        max_depth: int | None = 12,
        min_samples_split: int = 4,
        min_samples_leaf: int = 2,
        class_weight: str | dict[Any, Any] | None = (
            "balanced"
        ),
        random_state: int = 42,
        model_path: Path | str = (
            DEFAULT_MODEL_PATH
        ),
        metadata_path: Path | str = (
            DEFAULT_METADATA_PATH
        ),
    ) -> None:
        self.model_path = Path(
            model_path,
        )

        self.metadata_path = Path(
            metadata_path,
        )

        self.random_state = random_state

        self.model = RandomForestClassifier(
            n_estimators=max(
                10,
                _normalizar_inteiro(
                    n_estimators,
                    300,
                ),
            ),
            max_depth=max_depth,
            min_samples_split=max(
                2,
                _normalizar_inteiro(
                    min_samples_split,
                    4,
                ),
            ),
            min_samples_leaf=max(
                1,
                _normalizar_inteiro(
                    min_samples_leaf,
                    2,
                ),
            ),
            class_weight=class_weight,
            random_state=random_state,
            n_jobs=-1,
        )

        self.feature_names: list[str] = []
        self.metrics: SurvivalModelMetrics | None = None
        self.trained_at: str | None = None
        self.training_samples: int = 0
        self.is_trained: bool = False

    def train(
        self,
        dataset: dict[str, Any],
        *,
        test_size: float = 0.20,
    ) -> dict[str, Any]:
        """
        Treina e valida o modelo.
        """

        try:
            X, y, feature_names = _extrair_dataset(
                dataset,
            )

        except (
            TypeError,
            ValueError,
        ) as erro:
            return {
                "status": STATUS_AGUARDANDO_DADOS,
                "trained": False,
                "model_version": self.version,
                "message": str(erro),
            }

        total_amostras = len(X)

        if total_amostras < 20:
            return {
                "status": STATUS_AGUARDANDO_DADOS,
                "trained": False,
                "model_version": self.version,
                "total_samples": total_amostras,
                "message": (
                    "São necessárias pelo menos 20 "
                    "amostras para executar o treino."
                ),
            }

        positivos = sum(y)
        negativos = total_amostras - positivos

        if positivos < 2 or negativos < 2:
            return {
                "status": STATUS_AGUARDANDO_DADOS,
                "trained": False,
                "model_version": self.version,
                "total_samples": total_amostras,
                "positive_samples": positivos,
                "negative_samples": negativos,
                "message": (
                    "Cada classe precisa possuir pelo "
                    "menos duas amostras."
                ),
            }

        tamanho_teste = min(
            0.40,
            max(
                0.10,
                _normalizar_numero(
                    test_size,
                    0.20,
                ),
            ),
        )

        X_train, X_test, y_train, y_test = (
            train_test_split(
                X,
                y,
                test_size=tamanho_teste,
                random_state=self.random_state,
                stratify=y,
            )
        )

        self.model.fit(
            X_train,
            y_train,
        )

        previsoes = self.model.predict(
            X_test,
        )

        probabilidades = (
            self.model.predict_proba(
                X_test,
            )[:, 1]
        )

        self.metrics = _calcular_metricas(
            y_test,
            previsoes,
            probabilidades,
        )

        self.feature_names = feature_names
        self.training_samples = total_amostras
        self.trained_at = _agora_iso()
        self.is_trained = True

        return {
            "status": STATUS_OK,
            "trained": True,
            "model_version": self.version,
            "model_type": "RandomForestClassifier",
            "training_samples": total_amostras,
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "positive_samples": positivos,
            "negative_samples": negativos,
            "feature_count": len(feature_names),
            "metrics": self.metrics.to_dict(),
            "trained_at": self.trained_at,
        }

    def predict(
        self,
        vector: Sequence[Any],
    ) -> SurvivalPrediction:
        """
        Realiza uma previsão individual.
        """

        if not self.is_trained:
            raise RuntimeError(
                "O modelo ainda não foi treinado "
                "ou carregado."
            )

        vetor = [
            _normalizar_numero(
                valor,
                float("nan"),
            )
            for valor in vector
        ]

        if any(
            not math.isfinite(valor)
            for valor in vetor
        ):
            raise ValueError(
                "O vetor possui valores inválidos."
            )

        if len(vetor) != len(
            self.feature_names,
        ):
            raise ValueError(
                "O tamanho do vetor é incompatível "
                "com o modelo."
            )

        probabilidades = self.model.predict_proba(
            [vetor],
        )[0]

        classes = list(
            self.model.classes_,
        )

        indice_positivo = classes.index(1)

        survival_probability = _limitar(
            probabilidades[
                indice_positivo
            ]
            * 100
        )

        disappearance_probability = (
            100
            - survival_probability
        )

        survived = (
            survival_probability >= 50
        )

        return SurvivalPrediction(
            survived=survived,
            survival_probability=_arredondar(
                survival_probability,
                4,
            ),
            disappearance_probability=_arredondar(
                disappearance_probability,
                4,
            ),
            confidence=_classificar_confianca(
                survival_probability,
            ),
            model_version=self.version,
        )

    def feature_importances(
        self,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retorna a importância das features.
        """

        if not self.is_trained:
            return []

        importancias = [
            {
                "feature": nome,
                "importance": _arredondar(
                    importancia,
                    8,
                ),
            }
            for nome, importancia in zip(
                self.feature_names,
                self.model.feature_importances_,
            )
        ]

        importancias.sort(
            key=lambda item: item[
                "importance"
            ],
            reverse=True,
        )

        if limit is None:
            return importancias

        return importancias[
            :max(
                0,
                _normalizar_inteiro(limit),
            )
        ]

    def save(
        self,
    ) -> dict[str, Any]:
        """
        Persiste o modelo e seus metadados.
        """

        if not self.is_trained:
            raise RuntimeError(
                "Não existe modelo treinado "
                "para salvar."
            )

        self.model_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.metadata_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        pacote = {
            "model": self.model,
            "model_version": self.version,
            "feature_names": self.feature_names,
            "metrics": (
                self.metrics.to_dict()
                if self.metrics
                else {}
            ),
            "trained_at": self.trained_at,
            "training_samples": (
                self.training_samples
            ),
        }

        joblib.dump(
            pacote,
            self.model_path,
        )

        metadata = {
            "model_version": self.version,
            "model_type": "RandomForestClassifier",
            "feature_names": self.feature_names,
            "feature_count": len(
                self.feature_names,
            ),
            "metrics": (
                self.metrics.to_dict()
                if self.metrics
                else {}
            ),
            "trained_at": self.trained_at,
            "training_samples": (
                self.training_samples
            ),
            "model_path": str(
                self.model_path,
            ),
        }

        self.metadata_path.write_text(
            json.dumps(
                metadata,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )

        return {
            "status": STATUS_OK,
            "saved": True,
            **metadata,
        }

    def load(
        self,
    ) -> dict[str, Any]:
        """
        Carrega um modelo persistido.
        """

        if not self.model_path.exists():
            return {
                "status": (
                    "ARQUIVO_NAO_ENCONTRADO"
                ),
                "loaded": False,
                "model_path": str(
                    self.model_path,
                ),
            }

        pacote = joblib.load(
            self.model_path,
        )

        if not isinstance(
            pacote,
            dict,
        ):
            raise ValueError(
                "O arquivo do modelo possui "
                "formato inválido."
            )

        modelo = pacote.get(
            "model",
        )

        if not isinstance(
            modelo,
            RandomForestClassifier,
        ):
            raise ValueError(
                "O arquivo não contém um "
                "RandomForestClassifier válido."
            )

        self.model = modelo

        self.feature_names = [
            str(nome)
            for nome in pacote.get(
                "feature_names",
                [],
            )
        ]

        metrics_data = pacote.get(
            "metrics",
            {},
        )

        if isinstance(
            metrics_data,
            dict,
        ):
            campos_validos = {
                campo
                for campo in (
                    "accuracy",
                    "precision",
                    "recall",
                    "f1_score",
                    "roc_auc",
                    "true_negatives",
                    "false_positives",
                    "false_negatives",
                    "true_positives",
                    "test_samples",
                )
            }

            self.metrics = SurvivalModelMetrics(
                **{
                    chave: valor
                    for chave, valor
                    in metrics_data.items()
                    if chave in campos_validos
                }
            )

        self.trained_at = pacote.get(
            "trained_at",
        )

        self.training_samples = (
            _normalizar_inteiro(
                pacote.get(
                    "training_samples",
                )
            )
        )

        self.is_trained = True

        return {
            "status": STATUS_OK,
            "loaded": True,
            "model_version": pacote.get(
                "model_version",
                self.version,
            ),
            "feature_count": len(
                self.feature_names,
            ),
            "training_samples": (
                self.training_samples
            ),
            "trained_at": self.trained_at,
            "metrics": (
                self.metrics.to_dict()
                if self.metrics
                else {}
            ),
        }

    def status(
        self,
    ) -> dict[str, Any]:
        """
        Retorna o estado atual do modelo.
        """

        return {
            "model_version": self.version,
            "model_type": (
                "RandomForestClassifier"
            ),
            "is_trained": self.is_trained,
            "model_exists": (
                self.model_path.exists()
            ),
            "model_path": str(
                self.model_path,
            ),
            "metadata_path": str(
                self.metadata_path,
            ),
            "feature_count": len(
                self.feature_names,
            ),
            "training_samples": (
                self.training_samples
            ),
            "trained_at": self.trained_at,
            "metrics": (
                self.metrics.to_dict()
                if self.metrics
                else {}
            ),
        }


def criar_survival_model(
    **kwargs: Any,
) -> SurvivalModel:
    """
    Cria uma instância do modelo.
    """

    return SurvivalModel(
        **kwargs,
    )


def obter_status_survival_model() -> dict[str, Any]:
    """
    Retorna o estado do modelo persistido.
    """

    modelo = SurvivalModel()

    if modelo.model_path.exists():
        try:
            modelo.load()

        except Exception as erro:
            return {
                "status": STATUS_ERRO,
                "model_version": (
                    SURVIVAL_MODEL_VERSION
                ),
                "model_exists": True,
                "loaded": False,
                "erro": str(erro),
            }

    return {
        "status": STATUS_OK,
        **modelo.status(),
    }