import {
  BarChart3,
  Building2,
  CircleDollarSign,
  Lightbulb,
  ScanSearch,
  Sparkles,
  Target,
} from "lucide-react";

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

function obterInsightsValidos(insights) {
  if (!Array.isArray(insights)) {
    return [];
  }

  return insights.filter(
    (insight) =>
      typeof insight === "string" &&
      insight.trim().length > 0,
  );
}

export default function ExecutiveSummary({
  summary,
  insights = [],
}) {
  const melhorCasa = summary?.melhor_casa;
  const mercadoPrincipal =
    summary?.mercado_principal;

  const insightsValidos =
    obterInsightsValidos(insights);

  const indicadores = [
    {
      key: "melhor-casa",
      label: "Melhor casa",
      value:
        melhorCasa?.casa ??
        "Não disponível",
      description: `${
        melhorCasa?.quantidade ?? 0
      } ${
        melhorCasa?.quantidade === 1
          ? "participação"
          : "participações"
      }`,
      icon: <Building2 size={20} />,
      variant: "blue",
    },
    {
      key: "mercado-principal",
      label: "Mercado principal",
      value:
        mercadoPrincipal?.mercado ??
        "Não disponível",
      description: `${
        mercadoPrincipal?.quantidade ?? 0
      } ${
        mercadoPrincipal?.quantidade === 1
          ? "oportunidade"
          : "oportunidades"
      }`,
      icon: <Target size={20} />,
      variant: "purple",
    },
    {
      key: "lucro-medio",
      label: "Lucro médio",
      value: formatarPercentual(
        summary?.lucro_medio,
      ),
      description:
        "Média das surebets ativas",
      icon: (
        <CircleDollarSign size={20} />
      ),
      variant: "green",
    },
    {
      key: "total-surebets",
      label: "Total de surebets",
      value:
        summary?.total_surebets ?? 0,
      description:
        "Oportunidades analisadas",
      icon: <BarChart3 size={20} />,
      variant: "orange",
    },
  ];

  return (
    <section className="executive-summary">
      <div className="executive-summary__header">
        <div className="executive-summary__heading">
          <span className="executive-summary__eyebrow">
            <ScanSearch size={14} />
            Intelligence
          </span>

          <h2>Resumo Executivo</h2>

          <p>
            Visão consolidada das oportunidades
            monitoradas pelo BetScanner Pro.
          </p>
        </div>

        <div className="executive-summary__badge">
          <Sparkles size={15} />
          IA analítica
        </div>
      </div>

      <div className="executive-summary__grid">
        {indicadores.map((indicador) => (
          <article
            key={indicador.key}
            className={[
              "executive-summary__metric",
              `executive-summary__metric--${indicador.variant}`,
            ].join(" ")}
          >
            <div className="executive-summary__metric-top">
              <span className="executive-summary__metric-icon">
                {indicador.icon}
              </span>

              <small>{indicador.label}</small>
            </div>

            <strong>{indicador.value}</strong>

            <span>
              {indicador.description}
            </span>
          </article>
        ))}
      </div>

      <div className="executive-summary__insights">
        <div className="executive-summary__insights-header">
          <div className="executive-summary__insights-title">
            <span className="executive-summary__insights-icon">
              <Lightbulb size={19} />
            </span>

            <div>
              <strong>
                Insights automáticos
              </strong>

              <small>
                Análise dos dados atuais
              </small>
            </div>
          </div>

          <span className="executive-summary__insights-count">
            {insightsValidos.length}
          </span>
        </div>

        {insightsValidos.length === 0 ? (
          <div className="executive-summary__empty">
            <Lightbulb size={22} />

            <p>
              Ainda não há dados suficientes
              para gerar insights.
            </p>
          </div>
        ) : (
          <ul>
            {insightsValidos.map(
              (insight, index) => (
                <li
                  key={`${insight}-${index}`}
                >
                  <span
                    className="executive-summary__insight-dot"
                    aria-hidden="true"
                  />

                  <span>{insight}</span>
                </li>
              ),
            )}
          </ul>
        )}
      </div>
    </section>
  );
}