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

function formatarDados(historico) {
  return historico.map((item) => ({
    valor: item.valor,
    horario: new Date(
      item.data_hora,
    ).toLocaleTimeString("pt-BR", {
      hour: "2-digit",
      minute: "2-digit",
    }),
  }));
}

export default function OddHistoryChart({
  historico = [],
}) {
  const dados = formatarDados(historico);

  return (
    <div className="chart-card">
      <div className="chart-header">
        <h3>Evolução da Odd</h3>
      </div>

      <ResponsiveContainer
        width="100%"
        height={260}
      >
        <LineChart data={dados}>
          <CartesianGrid strokeDasharray="3 3" />

          <XAxis dataKey="horario" />

          <YAxis />

          <Tooltip />

          <Line
            type="monotone"
            dataKey="valor"
            stroke="#22c55e"
            strokeWidth={3}
            dot
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}