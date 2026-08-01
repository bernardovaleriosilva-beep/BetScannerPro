import "./ExecutiveSummary.css";

function formatarPercentual(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0,00%";
  }

  return `${numero.toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}%`;
}

export default function ExecutiveSummary({
  summary,
  insights = [],
}) {
  const melhorCasa = summary?.melhor_casa;
  const mercadoPrincipal = summary?.mercado_principal;

  return (
    <section className="executive-summary">
      <div className="executive-summary__header">
        <div>
          <span>Intelligence</span>
          <h2>Resumo Executivo</h2>
        </div>

        <div className="executive-summary__badge">
          IA analítica
        </div>
      </div>

      <div className="executive-summary__grid">
        <article>
          <small>Melhor casa</small>
          <strong>
            {melhorCasa?.casa ?? "Não disponível"}
          </strong>
          <span>
            {melhorCasa?.quantidade ?? 0} participação(ões)
          </span>
        </article>

        <article>
          <small>Mercado principal</small>
          <strong>
            {mercadoPrincipal?.mercado ?? "Não disponível"}
          </strong>
          <span>
            {mercadoPrincipal?.quantidade ?? 0} oportunidade(s)
          </span>
        </article>

        <article>
          <small>Lucro médio</small>
          <strong>
            {formatarPercentual(summary?.lucro_medio)}
          </strong>
          <span>Média das surebets ativas</span>
        </article>

        <article>
          <small>Total de surebets</small>
          <strong>
            {summary?.total_surebets ?? 0}
          </strong>
          <span>Oportunidades analisadas</span>
        </article>
      </div>

      <div className="executive-summary__insights">
        <div className="executive-summary__insights-title">
          <span aria-hidden="true">💡</span>
          <strong>Insights automáticos</strong>
        </div>

        {insights.length === 0 ? (
          <p>
            Ainda não há dados suficientes para gerar insights.
          </p>
        ) : (
          <ul>
            {insights.map((insight, index) => (
              <li key={`${insight}-${index}`}>
                {insight}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}