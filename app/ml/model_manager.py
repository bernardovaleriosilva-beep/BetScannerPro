from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any, Sequence

from app.ml.models.survival_model import (
    DEFAULT_METADATA_PATH,
    DEFAULT_MODEL_PATH,
    SURVIVAL_MODEL_VERSION,
    SurvivalModel,
)


LOGGER = logging.getLogger(__name__)

MODEL_MANAGER_VERSION = "1.0.0"

STATUS_OK = "OK"
STATUS_MODELO_INDISPONIVEL = "MODELO_INDISPONIVEL"
STATUS_ERRO = "ERRO"


class SurvivalModelManager:
    """
    Gerencia o modelo de sobrevivência em memória.

    Responsabilidades:

    - carregar o modelo persistido;
    - evitar carregamentos repetidos;
    - detectar atualização do arquivo;
    - recarregar automaticamente;
    - fornecer previsões em modo seguro;
    - disponibilizar informações de status.
    """

    version = MODEL_MANAGER_VERSION

    def __init__(
        self,
        *,
        model_path: Path | str = DEFAULT_MODEL_PATH,
        metadata_path: Path | str = DEFAULT_METADATA_PATH,
        auto_reload: bool = True,
    ) -> None:
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path)
        self.auto_reload = bool(auto_reload)

        self._lock = threading.RLock()
        self._model: SurvivalModel | None = None

        self._model_mtime_ns: int | None = None
        self._loaded_at_mtime_ns: int | None = None

        self._load_attempts = 0
        self._successful_loads = 0
        self._reloads = 0
        self._predictions = 0
        self._errors = 0

        self._last_error: str | None = None
        self._last_load_result: dict[str, Any] | None = None

    def _obter_mtime_modelo(
        self,
    ) -> int | None:
        """
        Obtém a data de modificação do arquivo em
        nanossegundos.
        """

        try:
            if not self.model_path.exists():
                return None

            return self.model_path.stat().st_mtime_ns

        except OSError:
            LOGGER.exception(
                "Não foi possível verificar a data "
                "de modificação do modelo."
            )

            return None

    def _modelo_foi_atualizado(
        self,
    ) -> bool:
        """
        Verifica se o arquivo persistido mudou desde
        o último carregamento.
        """

        mtime_atual = self._obter_mtime_modelo()

        self._model_mtime_ns = mtime_atual

        if mtime_atual is None:
            return False

        if self._loaded_at_mtime_ns is None:
            return True

        return mtime_atual != self._loaded_at_mtime_ns

    def modelo_disponivel(
        self,
    ) -> bool:
        """
        Verifica se existe um artefato de modelo.
        """

        return self.model_path.exists()

    def modelo_carregado(
        self,
    ) -> bool:
        """
        Verifica se existe modelo válido em memória.
        """

        return (
            self._model is not None
            and self._model.is_trained
        )

    def carregar(
        self,
        *,
        forcar: bool = False,
    ) -> dict[str, Any]:
        """
        Carrega o modelo persistido.

        Quando forcar=False, reaproveita o modelo já
        carregado caso o arquivo não tenha mudado.
        """

        with self._lock:
            self._load_attempts += 1

            if not self.model_path.exists():
                self._model = None
                self._loaded_at_mtime_ns = None
                self._last_error = None

                resultado = {
                    "status": STATUS_MODELO_INDISPONIVEL,
                    "loaded": False,
                    "reloaded": False,
                    "manager_version": self.version,
                    "model_version": SURVIVAL_MODEL_VERSION,
                    "model_path": str(self.model_path),
                    "message": (
                        "O modelo de sobrevivência ainda "
                        "não foi treinado."
                    ),
                }

                self._last_load_result = resultado

                return resultado

            atualizado = self._modelo_foi_atualizado()

            if (
                self.modelo_carregado()
                and not forcar
                and not atualizado
            ):
                resultado = {
                    "status": STATUS_OK,
                    "loaded": True,
                    "reloaded": False,
                    "reused": True,
                    "manager_version": self.version,
                    "model_version": self._model.version,
                    "model_path": str(self.model_path),
                    "feature_count": len(
                        self._model.feature_names
                    ),
                    "training_samples": (
                        self._model.training_samples
                    ),
                    "trained_at": self._model.trained_at,
                }

                self._last_load_result = resultado

                return resultado

            era_recarregamento = self.modelo_carregado()

            try:
                modelo = SurvivalModel(
                    model_path=self.model_path,
                    metadata_path=self.metadata_path,
                )

                resultado_modelo = modelo.load()

                if not resultado_modelo.get(
                    "loaded",
                    False,
                ):
                    self._model = None

                    resultado = {
                        "status": STATUS_MODELO_INDISPONIVEL,
                        "loaded": False,
                        "reloaded": False,
                        "manager_version": self.version,
                        "model_path": str(self.model_path),
                        "model_result": resultado_modelo,
                    }

                    self._last_load_result = resultado

                    return resultado

                self._model = modelo

                self._loaded_at_mtime_ns = (
                    self._obter_mtime_modelo()
                )

                self._model_mtime_ns = (
                    self._loaded_at_mtime_ns
                )

                self._successful_loads += 1

                if era_recarregamento:
                    self._reloads += 1

                self._last_error = None

                resultado = {
                    "status": STATUS_OK,
                    "loaded": True,
                    "reloaded": era_recarregamento,
                    "reused": False,
                    "manager_version": self.version,
                    "model_version": modelo.version,
                    "model_path": str(self.model_path),
                    "feature_count": len(
                        modelo.feature_names
                    ),
                    "training_samples": (
                        modelo.training_samples
                    ),
                    "trained_at": modelo.trained_at,
                    "metrics": (
                        modelo.metrics.to_dict()
                        if modelo.metrics
                        else {}
                    ),
                }

                self._last_load_result = resultado

                return resultado

            except Exception as erro:
                self._errors += 1
                self._last_error = str(erro)

                LOGGER.exception(
                    "Erro ao carregar o modelo de "
                    "sobrevivência."
                )

                resultado = {
                    "status": STATUS_ERRO,
                    "loaded": False,
                    "reloaded": False,
                    "manager_version": self.version,
                    "model_path": str(self.model_path),
                    "error": str(erro),
                }

                self._last_load_result = resultado

                return resultado

    def garantir_carregado(
        self,
    ) -> dict[str, Any]:
        """
        Garante que o modelo esteja carregado.

        Quando auto_reload=True, verifica se o arquivo
        foi atualizado antes de cada uso.
        """

        with self._lock:
            if not self.modelo_carregado():
                return self.carregar()

            if (
                self.auto_reload
                and self._modelo_foi_atualizado()
            ):
                return self.carregar(
                    forcar=True,
                )

            return {
                "status": STATUS_OK,
                "loaded": True,
                "reloaded": False,
                "reused": True,
                "manager_version": self.version,
                "model_version": (
                    self._model.version
                    if self._model
                    else SURVIVAL_MODEL_VERSION
                ),
            }

    def descarregar(
        self,
    ) -> dict[str, Any]:
        """
        Remove o modelo da memória.
        """

        with self._lock:
            estava_carregado = self.modelo_carregado()

            self._model = None
            self._loaded_at_mtime_ns = None

            return {
                "status": STATUS_OK,
                "unloaded": estava_carregado,
                "manager_version": self.version,
            }

    def recarregar(
        self,
    ) -> dict[str, Any]:
        """
        Força o recarregamento do modelo.
        """

        return self.carregar(
            forcar=True,
        )

    def prever(
        self,
        vector: Sequence[Any],
    ) -> dict[str, Any]:
        """
        Realiza uma previsão utilizando o modelo
        carregado.
        """

        with self._lock:
            carregamento = self.garantir_carregado()

            if not carregamento.get(
                "loaded",
                False,
            ):
                return {
                    "status": STATUS_MODELO_INDISPONIVEL,
                    "predicted": False,
                    "manager_version": self.version,
                    "model_version": (
                        SURVIVAL_MODEL_VERSION
                    ),
                    "survival_probability": None,
                    "disappearance_probability": None,
                    "confidence": "SEM_DADOS",
                    "load_result": carregamento,
                }

            if self._model is None:
                return {
                    "status": STATUS_MODELO_INDISPONIVEL,
                    "predicted": False,
                    "manager_version": self.version,
                    "survival_probability": None,
                    "disappearance_probability": None,
                    "confidence": "SEM_DADOS",
                }

            try:
                previsao = self._model.predict(
                    vector,
                )

                self._predictions += 1
                self._last_error = None

                return {
                    "status": STATUS_OK,
                    "predicted": True,
                    "manager_version": self.version,
                    "model_type": (
                        "RandomForestClassifier"
                    ),
                    **previsao.to_dict(),
                }

            except Exception as erro:
                self._errors += 1
                self._last_error = str(erro)

                LOGGER.exception(
                    "Erro ao executar previsão com o "
                    "modelo de sobrevivência."
                )

                return {
                    "status": STATUS_ERRO,
                    "predicted": False,
                    "manager_version": self.version,
                    "model_version": (
                        self._model.version
                    ),
                    "survival_probability": None,
                    "disappearance_probability": None,
                    "confidence": "SEM_DADOS",
                    "error": str(erro),
                }

    def prever_seguro(
        self,
        vector: Sequence[Any],
    ) -> dict[str, Any]:
        """
        Alias explícito para previsões que não devem
        lançar exceções.
        """

        try:
            return self.prever(
                vector,
            )

        except Exception as erro:
            self._errors += 1
            self._last_error = str(erro)

            LOGGER.exception(
                "Falha inesperada no Model Manager."
            )

            return {
                "status": STATUS_ERRO,
                "predicted": False,
                "manager_version": self.version,
                "model_version": (
                    SURVIVAL_MODEL_VERSION
                ),
                "survival_probability": None,
                "disappearance_probability": None,
                "confidence": "SEM_DADOS",
                "error": str(erro),
            }

    def importancias(
        self,
        *,
        limite: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retorna as features mais importantes.
        """

        with self._lock:
            carregamento = self.garantir_carregado()

            if not carregamento.get(
                "loaded",
                False,
            ):
                return []

            if self._model is None:
                return []

            return self._model.feature_importances(
                limit=limite,
            )

    def status(
        self,
    ) -> dict[str, Any]:
        """
        Retorna o estado completo do gerenciador.
        """

        with self._lock:
            mtime_atual = self._obter_mtime_modelo()

            modelo_status = (
                self._model.status()
                if self._model is not None
                else {}
            )

            return {
                "status": STATUS_OK,
                "manager_version": self.version,
                "model_version": (
                    SURVIVAL_MODEL_VERSION
                ),
                "auto_reload": self.auto_reload,
                "model_exists": (
                    self.model_path.exists()
                ),
                "model_loaded": (
                    self.modelo_carregado()
                ),
                "model_path": str(
                    self.model_path
                ),
                "metadata_path": str(
                    self.metadata_path
                ),
                "model_mtime_ns": mtime_atual,
                "loaded_at_mtime_ns": (
                    self._loaded_at_mtime_ns
                ),
                "model_changed_since_load": (
                    mtime_atual is not None
                    and self._loaded_at_mtime_ns
                    is not None
                    and mtime_atual
                    != self._loaded_at_mtime_ns
                ),
                "statistics": {
                    "load_attempts": (
                        self._load_attempts
                    ),
                    "successful_loads": (
                        self._successful_loads
                    ),
                    "reloads": self._reloads,
                    "predictions": (
                        self._predictions
                    ),
                    "errors": self._errors,
                },
                "last_error": self._last_error,
                "last_load_result": (
                    self._last_load_result
                ),
                "model": modelo_status,
            }


_MODEL_MANAGER_INSTANCE: (
    SurvivalModelManager | None
) = None

_MODEL_MANAGER_INSTANCE_LOCK = threading.Lock()


def obter_model_manager(
    *,
    model_path: Path | str = DEFAULT_MODEL_PATH,
    metadata_path: Path | str = DEFAULT_METADATA_PATH,
    auto_reload: bool = True,
) -> SurvivalModelManager:
    """
    Retorna a instância singleton do Model Manager.
    """

    global _MODEL_MANAGER_INSTANCE

    if _MODEL_MANAGER_INSTANCE is not None:
        return _MODEL_MANAGER_INSTANCE

    with _MODEL_MANAGER_INSTANCE_LOCK:
        if _MODEL_MANAGER_INSTANCE is None:
            _MODEL_MANAGER_INSTANCE = (
                SurvivalModelManager(
                    model_path=model_path,
                    metadata_path=metadata_path,
                    auto_reload=auto_reload,
                )
            )

    return _MODEL_MANAGER_INSTANCE


def resetar_model_manager() -> None:
    """
    Remove a instância singleton atual.

    Útil em testes e após mudanças de configuração.
    """

    global _MODEL_MANAGER_INSTANCE

    with _MODEL_MANAGER_INSTANCE_LOCK:
        if _MODEL_MANAGER_INSTANCE is not None:
            _MODEL_MANAGER_INSTANCE.descarregar()

        _MODEL_MANAGER_INSTANCE = None


def carregar_modelo_sobrevivencia(
    *,
    forcar: bool = False,
) -> dict[str, Any]:
    """
    Carrega o modelo usando o manager global.
    """

    return obter_model_manager().carregar(
        forcar=forcar,
    )


def prever_sobrevivencia(
    vector: Sequence[Any],
) -> dict[str, Any]:
    """
    Executa uma previsão usando o manager global.
    """

    return obter_model_manager().prever_seguro(
        vector,
    )


def obter_status_model_manager() -> dict[str, Any]:
    """
    Retorna o estado do manager global.
    """

    return obter_model_manager().status()