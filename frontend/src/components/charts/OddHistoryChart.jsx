import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import "./Chart.css";

function formatarNumero(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0,00";
  }

  return numero.toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function formatarDados(historico) {
  if (!Array.isArray(historico)) {
    return [];
  }

  return historico
    .map((item, index) => {
      const valor = Number(item?.valor);
      const data = new Date(item?.data_hora);

      if (
        !Number.isFinite(valor) ||
        Number.isNaN(data.getTime())
      ) {
        return null;
      }

      return {
        id:
          item?.id ??
          `${data.getTime()}-${index}`,
        valor,
        horario: data.toLocaleTimeString(
          "pt-BR",
          {
            hour: "2-digit",
            minute: "2-digit",
          },
        ),
        dataCompleta: data.toLocaleString(
          "pt-BR",
        ),
        timestamp: data.getTime(),
      };
    })
    .filter(Boolean)
    .sort(
      (a, b) =>
        a.timestamp - b.timestamp,
    );
}

function TooltipHistorico({
  active,
  payload,
}) {
  if (
    !active ||
    !Array.isArray(payload) ||
    payload.length === 0
  ) {
    return null;
  }

  const item = payload[0]?.payload;

  if (!item) {
    return null;
  }

  return (
    <div className="odd-history-tooltip">
      <small>{item.dataCompleta}</small>

      <strong>
        Odd {formatarNumero(item.valor)}
      </strong>
    </div>
  );
}

export default function OddHistoryChart({
  historico = [],
}) {
  const dados = formatarDados(historico);

  if (dados.length === 0) {
    return (
      <div className="chart-card odd-history-chart">
        <div className="chart-header">
          <div>
            <span className="chart-eyebrow">
              Histórico
            </span>

            <h3>Evolução da Odd</h3>
          </div>
        </div>

        <div className="odd-history-empty">
          Ainda não há pontos suficientes para
          exibir a evolução desta odd.
        </div>
      </div>
    );
  }

  const valores = dados.map(
    (item) => item.valor,
  );

  const menorValor = Math.min(...valores);
  const maiorValor = Math.max(...valores);

  const margem = Math.max(
    0.05,
    (maiorValor - menorValor) * 0.2,
  );

  return (
    <div className="chart-card odd-history-chart">
      <div className="chart-header">
        <div>
          <span className="chart-eyebrow">
            Histórico
          </span>

          <h3>Evolução da Odd</h3>
        </div>

        <span className="odd-history-points">
          {dados.length}{" "}
          {dados.length === 1
            ? "registro"
            : "registros"}
        </span>
      </div>

      <ResponsiveContainer
        width="100%"
        height={260}
      >
        <LineChart
          data={dados}
          margin={{
            top: 12,
            right: 12,
            bottom: 4,
            left: 0,
          }}
        >
          <CartesianGrid
            stroke="rgba(148, 163, 184, 0.14)"
            strokeDasharray="4 4"
            vertical={false}
          />

          <XAxis
            dataKey="horario"
            tick={{
              fill: "#94a3b8",
              fontSize: 11,
            }}
            axisLine={false}
            tickLine={false}
            minTickGap={20}
          />

          <YAxis
            domain={[
              menorValor - margem,
              maiorValor + margem,
            ]}
            tick={{
              fill: "#94a3b8",
              fontSize: 11,
            }}
            axisLine={false}
            tickLine={false}
            tickFormatter={formatarNumero}
            width={52}
          />

          <Tooltip
            content={<TooltipHistorico />}
          />

          <Line
            type="monotone"
            dataKey="valor"
            stroke="#22c55e"
            strokeWidth={3}
            dot={{
              r: 4,
              fill: "#22c55e",
              strokeWidth: 0,
            }}
            activeDot={{
              r: 6,
              fill: "#86efac",
              stroke: "#22c55e",
              strokeWidth: 2,
            }}
            isAnimationActive
            animationDuration={450}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}