from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


PREDICTION_MODEL_VERSION = "2.0.0"


@dataclass(slots=True)
class PredictionMetrics:
    """
    Armazena todas as métricas utilizadas pelo
    Prediction Engine.

    Esta classe não contém regras de negócio.
    Apenas organiza os dados utilizados pelo motor.
    """

    survival_probability: float = 0.0
    disappearance_probability: float = 0.0
    improvement_probability: float = 0.0

    expected_profit_percent: float = 0.0
    estimated_lifetime_minutes: float = 0.0

    opportunity_score: float = 0.0
    risk_score: float = 0.0
    volatility_score: float = 0.0
    consensus_score: float = 0.0
    trend_score: float = 0.0
    similarity_score: float = 0.0

    ai_recommendation_score: float = 0.0
    decision_score: float = 0.0

    total_similar_cases: int = 0
    survived_cases: int = 0
    disappeared_cases: int = 0

    average_survival_minutes: float = 0.0
    average_profit_percent: float = 0.0

    confidence_level: str = "SEM_DADOS"

    def to_dict(self) -> dict[str, Any]:
        """
        Converte a estrutura para dicionário.
        """

        return {
            "survival_probability": self.survival_probability,
            "disappearance_probability": self.disappearance_probability,
            "improvement_probability": self.improvement_probability,
            "expected_profit_percent": self.expected_profit_percent,
            "estimated_lifetime_minutes": self.estimated_lifetime_minutes,
            "opportunity_score": self.opportunity_score,
            "risk_score": self.risk_score,
            "volatility_score": self.volatility_score,
            "consensus_score": self.consensus_score,
            "trend_score": self.trend_score,
            "similarity_score": self.similarity_score,
            "ai_recommendation_score": self.ai_recommendation_score,
            "decision_score": self.decision_score,
            "total_similar_cases": self.total_similar_cases,
            "survived_cases": self.survived_cases,
            "disappeared_cases": self.disappeared_cases,
            "average_survival_minutes": self.average_survival_minutes,
            "average_profit_percent": self.average_profit_percent,
            "confidence_level": self.confidence_level,
        }

@dataclass(slots=True)
class PredictionComponent:
    """
    Representa um componente utilizado no cálculo
    final do Prediction Engine.
    """

    name: str
    score: float = 0.0
    weight: float = 0.0
    contribution: float = 0.0

    source: str = "HEURISTIC"
    available: bool = True

    description: str = ""
    metadata: dict[str, Any] = field(
        default_factory=dict,
    )

    def to_dict(
        self,
    ) -> dict[str, Any]:
        """
        Converte o componente para dicionário.
        """

        return {
            "name": self.name,
            "score": self.score,
            "weight": self.weight,
            "contribution": self.contribution,
            "source": self.source,
            "available": self.available,
            "description": self.description,
            "metadata": self.metadata,
        }

@dataclass(slots=True)
class PredictionResult:
    """
    Representa o resultado completo produzido pelo
    Prediction Engine.
    """

    engine: str = "PREDICTION_ENGINE"
    engine_version: str = PREDICTION_MODEL_VERSION

    status: str = "DADOS_INSUFICIENTES"

    score: float = 0.0
    classification: str = "INDEFINIDA"
    confidence: str = "MUITO_BAIXA"

    summary: str = ""

    metrics: PredictionMetrics = field(
        default_factory=PredictionMetrics,
    )

    components: list[PredictionComponent] = field(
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
        "A previsão é uma estimativa baseada nos "
        "dados disponíveis, em regras heurísticas "
        "e, quando disponível, em modelos de "
        "Machine Learning. Ela não garante o "
        "comportamento futuro da oportunidade."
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
            "score": self.score,
            "classification": self.classification,
            "confidence": self.confidence,
            "summary": self.summary,
            "metrics": self.metrics.to_dict(),
            "components": [
                component.to_dict()
                for component in self.components
            ],
            "positive_factors": list(
                self.positive_factors,
            ),
            "attention_factors": list(
                self.attention_factors,
            ),
            "metadata": dict(
                self.metadata,
            ),
            "disclaimer": self.disclaimer,
        }

    def add_component(
        self,
        component: PredictionComponent,
    ) -> None:
        """
        Adiciona um componente ao resultado.
        """

        if not isinstance(
            component,
            PredictionComponent,
        ):
            raise TypeError(
                "O componente deve ser uma "
                "instância de PredictionComponent.",
            )

        self.components.append(
            component,
        )

    def add_positive_factor(
        self,
        factor: str,
    ) -> None:
        """
        Adiciona um fator positivo não vazio.
        """

        texto = str(
            factor or "",
        ).strip()

        if texto:
            self.positive_factors.append(
                texto,
            )

    def add_attention_factor(
        self,
        factor: str,
    ) -> None:
        """
        Adiciona um fator de atenção não vazio.
        """

        texto = str(
            factor or "",
        ).strip()

        if texto:
            self.attention_factors.append(
                texto,
            )