import "./AIRecommendationCard.css";

function obterClasse(nivel) {
  switch ((nivel ?? "").toUpperCase()) {
    case "MUITO_ALTO":
      return "success";

    case "ALTO":
      return "good";

    case "MODERADO":
      return "warning";

    default:
      return "danger";
  }
}

export default function AIRecommendationCard({
  recommendation,
}) {
  if (!recommendation) {
    return (
      <section className="ai-card ai-card--empty">
        <h3>AI Recommendation</h3>

        <p>
          Nenhuma recomendação disponível.
        </p>
      </section>
    );
  }

  const classe = obterClasse(
    recommendation.nivel,
  );

  return (
    <section className="ai-card">
      <header className="ai-card-header">
        <div>
          <small>
            AI Recommendation
          </small>

          <h3>
            {recommendation.recomendacao}
          </h3>
        </div>

        <div
          className={
            "ai-score ai-score--" + classe
          }
        >
          {recommendation.score}%
        </div>
      </header>

      <div className="ai-level">
        {recommendation.nivel}
      </div>

      <p className="ai-conclusion">
        {recommendation.conclusao}
      </p>

      <div className="ai-columns">
        <div>
          <h4>Pontos positivos</h4>

          <ul>
            {recommendation.motivos_positivos?.map(
              (item) => (
                <li key={item}>
                  ✅ {item}
                </li>
              ),
            )}
          </ul>
        </div>

        <div>
          <h4>Riscos</h4>

          <ul>
            {recommendation.riscos?.map(
              (item) => (
                <li key={item}>
                  ⚠ {item}
                </li>
              ),
            )}
          </ul>
        </div>
      </div>

      <footer className="ai-footer">
        {recommendation.aviso}
      </footer>
    </section>
  );
}