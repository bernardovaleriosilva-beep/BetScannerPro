import "./AlertCenter.css";

export default function AlertCenter({
  surebets = [],
}) {
  const alertas = surebets.flatMap((surebet) =>
    (surebet.alertas ?? []).map((alerta) => ({
      id: `${surebet.id}-${alerta}`,
      alerta,
      jogo:
        surebet.jogo ??
        `${surebet.mandante} x ${surebet.visitante}`,
      lucro: surebet.lucro_percentual,
      score: surebet.opportunity_score,
    })),
  );

  return (
    <section className="alert-center">
      <div className="alert-center-header">
        <h2>🔔 Alertas Inteligentes</h2>

        <span>
          {alertas.length} ativos
        </span>
      </div>

      {alertas.length === 0 ? (
        <div className="alert-empty">
          Nenhum alerta ativo.
        </div>
      ) : (
        <div className="alert-list">
          {alertas.map((item) => (
            <article
              className="alert-card"
              key={item.id}
            >
              <strong>
                {item.alerta}
              </strong>

              <span>{item.jogo}</span>

              <small>
                Score {item.score} • +
                {item.lucro.toFixed(2)}%
              </small>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}