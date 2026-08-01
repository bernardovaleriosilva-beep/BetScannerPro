const cards = [
  {
    key: "jogos",
    icon: "⚽",
    title: "Jogos Monitorados",
    subtitle: "Em acompanhamento",
    value: (dashboard, jogos) =>
      dashboard.jogos ?? jogos.length,
  },
  {
    key: "odds",
    icon: "📈",
    title: "Odds Armazenadas",
    subtitle: "Base atual",
    value: (dashboard) =>
      dashboard.odds ?? 0,
  },
  {
    key: "surebets",
    icon: "💰",
    title: "Surebets Ativas",
    subtitle: "Oportunidades",
    value: (dashboard, _, surebets) =>
      dashboard.surebets_ativas ??
      surebets.length,
  },
  {
    key: "fontes",
    icon: "🏢",
    title: "Fontes Aprovadas",
    subtitle: "Casas monitoradas",
    value: (dashboard) =>
      dashboard.fontes_aprovadas ?? 0,
  },
];

export default function StatsCards({
  dashboard,
  jogos,
  surebets,
}) {
  return (
    <section className="cards">
      {cards.map((card) => (
        <article
          key={card.key}
          className="card card-premium"
        >
          <div className="card-premium__header">
            <div className="card-premium__icon">
              {card.icon}
            </div>

            <div>
              <small>{card.subtitle}</small>
              <span>{card.title}</span>
            </div>
          </div>

          <strong>
            {card.value(
              dashboard,
              jogos,
              surebets,
            )}
          </strong>

          <div className="card-premium__footer">
            <span className="card-premium__live">
              ● Atualização em tempo real
            </span>
          </div>
        </article>
      ))}
    </section>
  );
}