import "./StatCard.css";
import Card from "../Card/Card";

export default function StatCard({
  title,
  value,
  subtitle,
  icon,
  color = "#2563EB",
}) {
  return (
    <Card className="stat-card">
      <div className="stat-top">

        <span
          className="stat-icon"
          style={{
            background: color,
          }}
        >
          {icon}
        </span>

        <span className="stat-title">
          {title}
        </span>

      </div>

      <div className="stat-value">
        {value}
      </div>

      <div className="stat-subtitle">
        {subtitle}
      </div>

    </Card>
  );
}