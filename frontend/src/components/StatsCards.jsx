import {
  Building2,
  ChartNoAxesCombined,
  CircleDollarSign,
  RadioTower,
} from "lucide-react";

import StatCard from "../ui/StatCard/StatCard";

const cards = [
  {
    key: "jogos",
    icon: <RadioTower size={21} />,
    title: "Jogos Monitorados",
    subtitle: "Atualização em tempo real",
    color: "#2563eb",
    value: (dashboard, jogos) =>
      dashboard?.jogos ?? jogos.length,
  },
  {
    key: "odds",
    icon: <ChartNoAxesCombined size={21} />,
    title: "Odds Armazenadas",
    subtitle: "Base atual monitorada",
    color: "#7c3aed",
    value: (dashboard) =>
      dashboard?.odds ?? 0,
  },
  {
    key: "surebets",
    icon: <CircleDollarSign size={21} />,
    title: "Surebets Ativas",
    subtitle: "Oportunidades encontradas",
    color: "#16a34a",
    value: (dashboard, _, surebets) =>
      dashboard?.surebets_ativas ??
      surebets.length,
  },
  {
    key: "fontes",
    icon: <Building2 size={21} />,
    title: "Fontes Aprovadas",
    subtitle: "Casas monitoradas",
    color: "#ea580c",
    value: (dashboard) =>
      dashboard?.fontes_aprovadas ?? 0,
  },
];

export default function StatsCards({
  dashboard = {},
  jogos = [],
  surebets = [],
}) {
  return (
    <section
      className="cards stats-cards-premium"
      aria-label="Indicadores principais"
    >
      {cards.map((card) => (
        <StatCard
          key={card.key}
          title={card.title}
          value={card.value(
            dashboard,
            jogos,
            surebets,
          )}
          subtitle={card.subtitle}
          icon={card.icon}
          color={card.color}
        />
      ))}
    </section>
  );
}