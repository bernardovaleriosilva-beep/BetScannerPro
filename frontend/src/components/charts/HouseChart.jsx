import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

import "./Chart.css";

export default function HouseChart({ data = [] }) {
  return (
    <section className="chart-card">
      <div className="chart-header">
        <div>
          <span>Analytics</span>
          <h2>Top Casas de Apostas</h2>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={320}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="4 4" />

          <XAxis dataKey="nome" />

          <YAxis />

          <Tooltip />

          <Bar
            dataKey="quantidade"
            fill="#3b82f6"
            radius={[8, 8, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </section>
  );
}