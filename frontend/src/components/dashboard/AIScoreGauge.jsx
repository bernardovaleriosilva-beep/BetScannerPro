import "./AIScoreGauge.css";

function obterScore(recommendation) {
  if (!recommendation) {
    return 0;
  }

  return Number(
    recommendation.score ??
    recommendation.decision_score ??
    0,
  );
}

function obterClasse(score) {
  if (score >= 85) {
    return "excellent";
  }

  if (score >= 70) {
    return "good";
  }

  if (score >= 50) {
    return "warning";
  }

  return "danger";
}

function obterTitulo(score) {
  if (score >= 85) {
    return "Excelente";
  }

  if (score >= 70) {
    return "Muito Bom";
  }

  if (score >= 50) {
    return "Moderado";
  }

  return "Baixo";
}

export default function AIScoreGauge({
  recommendation,
}) {
  const score = obterScore(
    recommendation,
  );

  const classe =
    obterClasse(score);

  const porcentagem =
    Math.max(
      0,
      Math.min(score, 100),
    );

  return (
    <section className="ai-gauge">

      <small>
        AI SCORE
      </small>

      <div
        className={
          "ai-gauge-circle ai-gauge-circle--" +
          classe
        }
      >
        <svg viewBox="0 0 120 120">

          <circle
            className="ai-gauge-bg"
            cx="60"
            cy="60"
            r="52"
          />

          <circle
            className="ai-gauge-progress"
            cx="60"
            cy="60"
            r="52"
            style={{
              strokeDasharray:
                327,
              strokeDashoffset:
                327 -
                (327 *
                  porcentagem) /
                  100,
            }}
          />

        </svg>

        <div className="ai-gauge-value">

          <strong>
            {score.toFixed(0)}
          </strong>

          <span>%</span>

        </div>

      </div>

      <h3>
        {obterTitulo(score)}
      </h3>

      <p>
        Score calculado pela
        inteligência do
        BetScanner Pro.
      </p>

    </section>
  );
}