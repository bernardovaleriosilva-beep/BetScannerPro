export default function StatsCards({
  dashboard,
  jogos,
  surebets,
}) {
  return (
    <section className="cards">
      <article className="card">
        <span>Jogos monitorados</span>

        <strong>
          {dashboard.jogos ?? jogos.length}
        </strong>
      </article>

      <article className="card">
        <span>Odds armazenadas</span>

        <strong>
          {dashboard.odds ?? 0}
        </strong>
      </article>

      <article className="card">
        <span>Surebets ativas</span>

        <strong>
          {dashboard.surebets_ativas ??
            surebets.length}
        </strong>
      </article>

      <article className="card">
        <span>Fontes aprovadas</span>

        <strong>
          {dashboard.fontes_aprovadas ?? 0}
        </strong>
      </article>
    </section>
  );
}