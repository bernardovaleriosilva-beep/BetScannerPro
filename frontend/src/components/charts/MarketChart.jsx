import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import "./Chart.css";

function TooltipPersonalizado({
  active,
  payload,
  label,
}) {
  if (!active || !payload?.length) {
    return null;
  }

  return (
    <div className="chart-tooltip">
      <strong>{label}</strong>

      <span>
        Quantidade: {payload[0].value}
      </span>
    </div>
  );
}

export default function MarketChart({ data = [] }) {
  const dadosValidos = Array.isArray(data)
    ? data.filter(
        (item) =>
          item?.nome &&
          Number.isFinite(Number(item.quantidade)),
      )
    : [];

  return (
    <section className="chart-card">
      <div className="chart-header">
        <div>
          <span>Analytics</span>
          <h2>Odds por mercado</h2>
        </div>

        <small>
          {dadosValidos.length} mercados
        </small>
      </div>

      {dadosValidos.length === 0 ? (
        <div className="chart-empty">
          Nenhum dado de mercado disponível.
        </div>
      ) : (
        <div className="chart-content">
          <ResponsiveContainer
            width="100%"
            height={320}
          >
            <BarChart
              data={dadosValidos}
              margin={{
                top: 10,
                right: 10,
                left: 0,
                bottom: 10,
              }}
            >
              <CartesianGrid
                stroke="rgba(148, 163, 184, 0.12)"
                strokeDasharray="4 4"
                vertical={false}
              />

              <XAxis
                dataKey="nome"
                stroke="#94a3b8"
                tickLine={false}
                axisLine={false}
              />

              <YAxis
                allowDecimals={false}
                stroke="#94a3b8"
                tickLine={false}
                axisLine={false}
              />

              <Tooltip
                content={<TooltipPersonalizado />}
                cursor={{
                  fill: "rgba(34, 197, 94, 0.05)",
                }}
              />

              <Bar
                dataKey="quantidade"
                fill="#22c55e"
                radius={[8, 8, 0, 0]}
                maxBarSize={90}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </section>
  );
}