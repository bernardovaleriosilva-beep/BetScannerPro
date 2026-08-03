from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


DECISION_MODEL_VERSION = "2.0.0"


@dataclass(slots=True)
class DecisionMetrics:
    """
    Métricas utilizadas pelo Decision Engine.

    Esta estrutura apenas organiza dados.
    Não contém regras de negócio.
    """

    prediction_score: float = 0.0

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

    recommended_stake_percent: float = 0.0

    urgency_score: float = 0.0

    confidence_level: str = "SEM_DADOS"

    def to_dict(self) -> dict[str, Any]:

        return {
            "prediction_score": self.prediction_score,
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
            "recommended_stake_percent": self.recommended_stake_percent,
            "urgency_score": self.urgency_score,
            "confidence_level": self.confidence_level,
        }

@dataclass(slots=True)
class DecisionComponent:
    """
    Representa um componente utilizado no cálculo
    da decisão final.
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
class DecisionResult:
    """
    Resultado produzido pelo Decision Engine.
    """

    engine: str = "DECISION_ENGINE"
    engine_version: str = DECISION_MODEL_VERSION

    status: str = "OK"

    decision: str = "AGUARDAR"

    score: float = 0.0

    classification: str = "BAIXA"

    confidence: str = "SEM_DADOS"

    priority: str = "NORMAL"

    summary: str = ""

    metrics: DecisionMetrics = field(
        default_factory=DecisionMetrics,
    )

    components: list[DecisionComponent] = field(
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
        "A decisão é baseada em regras heurísticas, "
        "estatísticas e modelos disponíveis. "
        "Ela não garante lucro nem elimina riscos "
        "operacionais das casas de apostas."
    )

    def add_component(
        self,
        component: DecisionComponent,
    ) -> None:

        self.components.append(
            component,
        )

    def add_positive_factor(
        self,
        factor: str,
    ) -> None:

        if factor:
            self.positive_factors.append(
                factor,
            )

    def add_attention_factor(
        self,
        factor: str,
    ) -> None:

        if factor:
            self.attention_factors.append(
                factor,
            )

    def to_dict(
        self,
    ) -> dict[str, Any]:

        return {
            "engine": self.engine,
            "engine_version": self.engine_version,
            "status": self.status,
            "decision": self.decision,
            "score": self.score,
            "classification": self.classification,
            "confidence": self.confidence,
            "priority": self.priority,
            "summary": self.summary,
            "metrics": self.metrics.to_dict(),
            "components": [
                componente.to_dict()
                for componente in self.components
            ],
            "positive_factors": self.positive_factors,
            "attention_factors": self.attention_factors,
            "metadata": self.metadata,
            "disclaimer": self.disclaimer,
        }

