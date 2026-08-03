from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


NEAR_MODELS_VERSION = "1.0.0"


@dataclass(slots=True)
class NearOdd:
    """
    Representa uma odd selecionada para o cálculo
    de proximidade da surebet.
    """

    resultado: str
    odd: float
    casa: str = "SEM_DADOS"
    mercado: str = "SEM_DADOS"
    probabilidade_implicita: float = 0.0
    metadata: dict[str, Any] = field(
        default_factory=dict,
    )

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return {
            "resultado": self.resultado,
            "odd": self.odd,
            "casa": self.casa,
            "mercado": self.mercado,
            "probabilidade_implicita": (
                self.probabilidade_implicita
            ),
            "metadata": self.metadata,
        }


@dataclass(slots=True)
class NearSurebetMetrics:
    """
    Métricas matemáticas do Near Surebet Engine.
    """

    quantidade_odds: int = 0
    quantidade_casas: int = 0

    soma_probabilidades: float = 0.0
    distancia_surebet: float = 0.0
    distancia_percentual: float = 0.0
    lucro_teorico_percentual: float = 0.0

    near_score: float = 0.0

    odd_media: float = 0.0
    odd_minima: float = 0.0
    odd_maxima: float = 0.0
    odd_alvo_media: float = 0.0

    variacao_odd_necessaria_percentual: float = 0.0

    quantidade_resultados: int = 0
    mercados_validos: int = 0

    def to_dict(
        self,
    ) -> dict[str, Any]:
        return {
            "quantidade_odds": self.quantidade_odds,
            "quantidade_casas": self.quantidade_casas,
            "soma_probabilidades": (
                self.soma_probabilidades
            ),
            "distancia_surebet": (
                self.distancia_surebet
            ),
            "distancia_percentual": (
                self.distancia_percentual
            ),
            "lucro_teorico_percentual": (
                self.lucro_teorico_percentual
            ),
            "near_score": self.near_score,
            "odd_media": self.odd_media,
            "odd_minima": self.odd_minima,
            "odd_maxima": self.odd_maxima,
            "odd_alvo_media": self.odd_alvo_media,
            "variacao_odd_necessaria_percentual": (
                self.variacao_odd_necessaria_percentual
            ),
            "quantidade_resultados": (
                self.quantidade_resultados
            ),
            "mercados_validos": (
                self.mercados_validos
            ),
        }


@dataclass(slots=True)
class NearSurebetResult:
    """
    Resultado completo do Near Surebet Engine.
    """

    engine: str = "NEAR_SUREBET_ENGINE"
    engine_version: str = "1.0.0"

    status: str = "DADOS_INSUFICIENTES"
    classification: str = "DADOS_INSUFICIENTES"
    priority: str = "SEM_DADOS"
    confidence: str = "SEM_DADOS"

    monitor: bool = False
    near_score: float = 0.0

    summary: str = (
        "Não existem dados suficientes para avaliar "
        "a proximidade da oportunidade."
    )

    metrics: NearSurebetMetrics = field(
        default_factory=NearSurebetMetrics,
    )

    odds: list[NearOdd] = field(
        default_factory=list,
    )

    positive_factors: list[str] = field(
        default_factory=list,
    )

    attention_factors: list[str] = field(
        default_factory=list,
    )

    metadata: dict[str, Any] = field(
        default_factory=dict,
    )

    disclaimer: str = (
        "O Near Surebet Engine estima a proximidade "
        "matemática de uma combinação em relação ao "
        "limite de arbitragem. A classificação não "
        "garante que as odds melhorarão, permanecerão "
        "disponíveis ou serão aceitas pelas casas."
    )

    def add_positive_factor(
        self,
        fator: str,
    ) -> None:
        """
        Adiciona um fator positivo sem duplicação.
        """

        texto = str(
            fator or "",
        ).strip()

        if (
            texto
            and texto not in self.positive_factors
        ):
            self.positive_factors.append(
                texto,
            )

    def add_attention_factor(
        self,
        fator: str,
    ) -> None:
        """
        Adiciona um fator de atenção sem duplicação.
        """

        texto = str(
            fator or "",
        ).strip()

        if (
            texto
            and texto not in self.attention_factors
        ):
            self.attention_factors.append(
                texto,
            )

    def add_odd(
        self,
        odd: NearOdd,
    ) -> None:
        """
        Adiciona uma odd ao resultado.
        """

        if isinstance(
            odd,
            NearOdd,
        ):
            self.odds.append(
                odd,
            )

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o resultado completo para dicionário.
        """

        return {
            "engine": self.engine,
            "engine_version": self.engine_version,
            "status": self.status,
            "classification": self.classification,
            "priority": self.priority,
            "confidence": self.confidence,
            "monitor": self.monitor,
            "near_score": self.near_score,
            "summary": self.summary,
            "metrics": self.metrics.to_dict(),
            "odds": [
                odd.to_dict()
                for odd in self.odds
            ],
            "positive_factors": (
                list(
                    self.positive_factors,
                )
            ),
            "attention_factors": (
                list(
                    self.attention_factors,
                )
            ),
            "metadata": dict(
                self.metadata,
            ),
            "disclaimer": self.disclaimer,
        }