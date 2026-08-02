import {
  Activity,
  BrainCircuit,
  Clock3,
  Flame,
  Heart,
  RadioTower,
  Sparkles,
} from "lucide-react";

import { useFavorites } from "../../context/FavoritesContext";

import "./CommandCenter.css";

function formatarLucro(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0,00";
  }

  return numero.toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function formatarHorario(data) {
  if (!data) {
    return "Agora";
  }

  const valor = new Date(data);

  if (Number.isNaN(valor.getTime())) {
    return "Agora";
  }

  return valor.toLocaleTimeString("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export default function CommandCenter({
  dashboard,
  melhorSurebet,
}) {
  const { totalFavoritos } = useFavorites();

  const ultimaAtualizacao = formatarHorario(
    dashboard?.ultima_atualizacao,
  );

  const indicadores = [
    {
      key: "favoritos",
      label: "Favoritos",
      value: totalFavoritos,
      icon: <Heart size={20} />,
      variant: "pink",
    },
    {
      key: "surebets",
      label: "Surebets ativas",
      value: dashboard?.surebets_ativas ?? 0,
      icon: <RadioTower size={20} />,
      variant: "blue",
    },
    {
      key: "lucro",
      label: "Melhor lucro",
      value: `+${formatarLucro(
        melhorSurebet?.lucro_percentual,
      )}%`,
      icon: <Flame size={20} />,
      variant: "orange",
    },
    {
      key: "atualizacao",
      label: "Atualização",
      value: ultimaAtualizacao,
      icon: <Clock3 size={20} />,
      variant: "purple",
    },
  ];

  return (
    <section className="command-center">
      <div className="command-center__header">
        <div>
          <span className="command-center__eyebrow">
            <Activity size={14} />
            Centro de Comando
          </span>

          <h2>
            <Sparkles size={22} />
            BetScanner Pro
          </h2>

          <p>
            Visão rápida do estado operacional e das
            principais oportunidades.
          </p>
        </div>

        <div className="command-center__status">
          <span
            className="command-center__status-dot"
            aria-hidden="true"
          />

          Scanner online
        </div>
      </div>

      <div className="command-center__grid">
        {indicadores.map((indicador) => (
          <article
            key={indicador.key}
            className={[
              "command-center__card",
              `command-center__card--${indicador.variant}`,
            ].join(" ")}
          >
            <span className="command-center__card-icon">
              {indicador.icon}
            </span>

            <div>
              <small>{indicador.label}</small>
              <strong>{indicador.value}</strong>
            </div>
          </article>
        ))}
      </div>

      <div className="command-center__intelligence">
        <div className="command-center__intelligence-icon">
          <BrainCircuit size={21} />
        </div>

        <div>
          <strong>Status inteligente</strong>

          <p>
            {melhorSurebet
              ? "Excelente oportunidade encontrada. O sistema identificou uma surebet ativa com boa relação entre lucro e retorno."
              : "Nenhuma surebet ativa no momento. O scanner continua monitorando os mercados em tempo real."}
          </p>
        </div>
      </div>
    </section>
  );
}