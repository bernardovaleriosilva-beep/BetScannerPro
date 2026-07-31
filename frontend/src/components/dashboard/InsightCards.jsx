import "./InsightCards.css";

export default function InsightCards({ analytics }) {
  const mercadoPrincipal =
    analytics?.mercados?.[0] ?? null;

  const casaPrincipal =
    analytics?.casas?.[0] ?? null;

  const resumo = analytics?.resumo ?? {};

  return (
    <section className="insight-grid">
      <div className="insight-card">
        <span>🏆 Mercado Principal</span>
        <strong>
          {mercadoPrincipal?.nome ?? "--"}
        </strong>
        <small>
          {mercadoPrincipal?.quantidade ?? 0} odds
        </small>
      </div>

      <div className="insight-card">
        <span>🏦 Casa Líder</span>
        <strong>
          {casaPrincipal?.nome ?? "--"}
        </strong>
        <small>
          {casaPrincipal?.quantidade ?? 0} odds
        </small>
      </div>

      <div className="insight-card">
        <span>⚽ Jogos</span>
        <strong>{resumo.jogos ?? 0}</strong>
        <small>Monitorados</small>
      </div>

      <div className="insight-card">
        <span>📊 Odds</span>
        <strong>{resumo.odds ?? 0}</strong>
        <small>Cadastradas</small>
      </div>
    </section>
  );
}