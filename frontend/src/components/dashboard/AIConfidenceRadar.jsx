import {
  Activity,
  BrainCircuit,
  Gauge,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";

import "./AIConfidenceRadar.css";

function normalizarNumero(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return 0;
  }

  return Math.max(
    0,
    Math.min(100, numero),
  );
}

function normalizarTexto(
  valor,
  padrao = "SEM_DADOS",
) {
  const texto = String(
    valor ?? "",
  ).trim();

  return texto || padrao;
}

function calcularMedia(valores) {
  const numerosValidos = valores
    .map(normalizarNumero)
    .filter((valor) => valor > 0);

  if (numerosValidos.length === 0) {
    return 0;
  }

  const total = numerosValidos.reduce(
    (soma, valor) => soma + valor,
    0,
  );

  return normalizarNumero(
    total / numerosValidos.length,
  );
}

function obterClassificacao(score) {
  if (score >= 90) {
    return {
      titulo: "Muito alta",
      classe: "excellent",
      descricao:
        "Os indicadores consolidados apresentam confiança muito elevada.",
    };
  }

  if (score >= 75) {
    return {
      titulo: "Alta",
      classe: "good",
      descricao:
        "A maior parte dos indicadores está em nível favorável.",
    };
  }

  if (score >= 55) {
    return {
      titulo: "Moderada",
      classe: "warning",
      descricao:
        "Existem sinais positivos, mas ainda há fatores que exigem atenção.",
    };
  }

  return {
    titulo: "Baixa",
    classe: "danger",
    descricao:
      "Os indicadores atuais ainda não apresentam confiança suficiente.",
  };
}

function obterRisco({
  disappearanceProbability,
  volatility,
  oddsEmAlerta,
}) {
  const volatilidade =
    normalizarTexto(
      volatility,
      "SEM_DADOS",
    ).toUpperCase();

  if (
    disappearanceProbability >= 35 ||
    volatilidade === "ALTA" ||
    oddsEmAlerta >= 2
  ) {
    return {
      titulo: "Elevado",
      classe: "danger",
    };
  }

  if (
    disappearanceProbability >= 18 ||
    volatilidade === "MEDIA" ||
    oddsEmAlerta === 1
  ) {
    return {
      titulo: "Moderado",
      classe: "warning",
    };
  }

  return {
    titulo: "Baixo",
    classe: "success",
  };
}

function obterMetricas(surebet) {
  const prediction =
    surebet?.prediction_center &&
    typeof surebet.prediction_center ===
      "object"
      ? surebet.prediction_center
      : {};

  const indicadoresPrediction =
    prediction?.indicadores &&
    typeof prediction.indicadores ===
      "object"
      ? prediction.indicadores
      : {};

  const surebetIntelligence =
    surebet?.surebet_intelligence &&
    typeof surebet.surebet_intelligence ===
      "object"
      ? surebet.surebet_intelligence
      : {};

  const opportunity = normalizarNumero(
    surebet?.opportunity_score,
  );

  const opportunityIntelligence =
    normalizarNumero(
      surebet
        ?.opportunity_intelligence_score,
    );

  const predictionScore =
    normalizarNumero(
      prediction.prediction_score ??
        surebet?.prediction_score,
    );

  const decisionScore =
    normalizarNumero(
      surebet?.decision_score,
    );

  const aiRecommendation =
    normalizarNumero(
      surebet?.ai_recommendation_score,
    );

  const surebetScore =
    normalizarNumero(
      surebet?.surebet_intelligence_score ??
        surebetIntelligence.score,
    );

  const survivalProbability =
    normalizarNumero(
      prediction.survival_probability ??
        surebet?.survival_probability,
    );

  const predictionConfidence =
    normalizarNumero(
      indicadoresPrediction
        .confianca_previsoes_odds,
    );

  const metricas = [
    {
      id: "opportunity",
      titulo: "Opportunity",
      valor: opportunity,
      Icone: Target,
    },
    {
      id: "prediction",
      titulo: "Prediction",
      valor: predictionScore,
      Icone: BrainCircuit,
    },
    {
      id: "decision",
      titulo: "Decision",
      valor: decisionScore,
      Icone: Gauge,
    },
    {
      id: "recommendation",
      titulo: "AI Recommendation",
      valor: aiRecommendation,
      Icone: Sparkles,
    },
    {
      id: "surebet",
      titulo: "Surebet Intelligence",
      valor: surebetScore,
      Icone: Activity,
    },
    {
      id: "survival",
      titulo: "Sobrevivência",
      valor: survivalProbability,
      Icone: ShieldCheck,
    },
  ];

  const scoreFinal = calcularMedia([
    opportunity,
    opportunityIntelligence,
    predictionScore,
    decisionScore,
    aiRecommendation,
    surebetScore,
    survivalProbability,
    predictionConfidence,
  ]);

  return {
    metricas,
    scoreFinal,
    prediction,
    indicadoresPrediction,
    surebetIntelligence,
  };
}

function BarraMetrica({
  titulo,
  valor,
  Icone,
}) {
  const percentual =
    normalizarNumero(valor);

  return (
    <article className="confidence-radar-metric">
      <div className="confidence-radar-metric__header">
        <div>
          <Icone size={16} />

          <span>{titulo}</span>
        </div>

        <strong>
          {percentual.toFixed(1)}%
        </strong>
      </div>

      <div
        className="confidence-radar-metric__track"
        role="progressbar"
        aria-label={`${titulo}: ${percentual.toFixed(
          1,
        )}%`}
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow={percentual}
      >
        <span
          style={{
            width: `${percentual}%`,
          }}
        />
      </div>
    </article>
  );
}

export default function AIConfidenceRadar({
  surebet,
}) {
  if (!surebet) {
    return (
      <section className="confidence-radar confidence-radar--empty">
        <BrainCircuit size={44} />

        <h3>AI Confidence Radar</h3>

        <p>
          Nenhuma oportunidade disponível para
          análise de confiança.
        </p>
      </section>
    );
  }

  const {
    metricas,
    scoreFinal,
    prediction,
    indicadoresPrediction,
    surebetIntelligence,
  } = obterMetricas(surebet);

  const classificacao =
    obterClassificacao(scoreFinal);

  const disappearanceProbability =
    normalizarNumero(
      prediction.disappearance_probability ??
        surebet.disappearance_probability,
    );

  const oddsEmAlerta = Math.max(
    0,
    Number(
      indicadoresPrediction.odds_em_alerta ??
        surebetIntelligence.odds_em_alerta ??
        0,
    ) || 0,
  );

  const volatilidade =
    normalizarTexto(
      indicadoresPrediction.volatilidade ??
        surebet.volatilidade,
      "SEM_DADOS",
    ).toUpperCase();

  const risco = obterRisco({
    disappearanceProbability,
    volatility: volatilidade,
    oddsEmAlerta,
  });

  const consistencia = normalizarNumero(
    indicadoresPrediction
      .confianca_previsoes_odds,
  );

  const tendenciasSubindo = Math.max(
    0,
    Number(
      indicadoresPrediction
        .tendencias_subindo ??
        surebetIntelligence
          .tendencias_subindo ??
        0,
    ) || 0,
  );

  const totalOdds = Math.max(
    0,
    Number(
      indicadoresPrediction.total_odds ??
        surebet.odds_analisadas ??
        0,
    ) || 0,
  );

  return (
    <section className="confidence-radar">
      <header className="confidence-radar-header">
        <div>
          <small>
            Inteligência consolidada
          </small>

          <h2>
            AI Confidence Radar
          </h2>
        </div>

        <div
          className={[
            "confidence-radar-badge",
            `confidence-radar-badge--${classificacao.classe}`,
          ].join(" ")}
        >
          {classificacao.titulo}
        </div>
      </header>

      <div className="confidence-radar-content">
        <div
          className={[
            "confidence-radar-score",
            `confidence-radar-score--${classificacao.classe}`,
          ].join(" ")}
        >
          <svg
            viewBox="0 0 120 120"
            aria-hidden="true"
          >
            <circle
              className="confidence-radar-score__background"
              cx="60"
              cy="60"
              r="51"
            />

            <circle
              className="confidence-radar-score__progress"
              cx="60"
              cy="60"
              r="51"
              style={{
                strokeDasharray: 321,
                strokeDashoffset:
                  321 -
                  (321 * scoreFinal) /
                    100,
              }}
            />
          </svg>

          <div className="confidence-radar-score__value">
            <strong>
              {scoreFinal.toFixed(1)}
            </strong>

            <span>/100</span>
          </div>
        </div>

        <div className="confidence-radar-summary">
          <small>Score consolidado</small>

          <strong>
            Confiança {classificacao.titulo}
          </strong>

          <p>
            {classificacao.descricao}
          </p>

          <div className="confidence-radar-summary__tags">
            <span
              className={`confidence-radar-tag confidence-radar-tag--${risco.classe}`}
            >
              Risco {risco.titulo}
            </span>

            <span className="confidence-radar-tag">
              Volatilidade{" "}
              {volatilidade.replaceAll(
                "_",
                " ",
              )}
            </span>
          </div>
        </div>
      </div>

      <div className="confidence-radar-metrics">
        {metricas.map((metrica) => (
          <BarraMetrica
            key={metrica.id}
            titulo={metrica.titulo}
            valor={metrica.valor}
            Icone={metrica.Icone}
          />
        ))}
      </div>

      <div className="confidence-radar-details">
        <article>
          <small>Consistência preditiva</small>

          <strong>
            {consistencia.toFixed(1)}%
          </strong>

          <span>
            confiança média das previsões
          </span>
        </article>

        <article>
          <small>Tendências positivas</small>

          <strong>
            {tendenciasSubindo}/{totalOdds}
          </strong>

          <span>
            odds atualmente subindo
          </span>
        </article>

        <article>
          <small>Odds em alerta</small>

          <strong>{oddsEmAlerta}</strong>

          <span>
            pontos que exigem atenção
          </span>
        </article>

        <article>
          <small>Chance de desaparecer</small>

          <strong>
            {disappearanceProbability.toFixed(
              1,
            )}
            %
          </strong>

          <span>
            estimativa heurística
          </span>
        </article>
      </div>

      <footer className="confidence-radar-footer">
        <TrendingUp size={16} />

        <span>
          Painel calculado com os indicadores
          disponíveis. Os valores não representam
          garantia de permanência, lucro ou
          resultado.
        </span>
      </footer>
    </section>
  );
}