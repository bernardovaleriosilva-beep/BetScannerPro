import {
  Activity,
  CheckCircle2,
  Clock3,
  RadioTower,
  Target,
} from "lucide-react";

import "./RecentActivity.css";

function formatarHorario(data) {
  if (!data) {
    return "--:--";
  }

  const valor = new Date(data);

  if (Number.isNaN(valor.getTime())) {
    return "--:--";
  }

  return valor.toLocaleTimeString("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatarDataCompleta(data) {
  if (!data) {
    return "Atualização ainda não disponível";
  }

  const valor = new Date(data);

  if (Number.isNaN(valor.getTime())) {
    return "Atualização ainda não disponível";
  }

  return valor.toLocaleString("pt-BR");
}

export default function RecentActivity({
  ultimaAtualizacao,
  quantidadeJogos,
  quantidadeSurebets,
}) {
  const jogos = Number(
    quantidadeJogos ?? 0,
  );

  const surebets = Number(
    quantidadeSurebets ?? 0,
  );

  const horario = formatarHorario(
    ultimaAtualizacao,
  );

  const atividades = [
    {
      id: "scanner",
      hora: horario,
      titulo: "Dados sincronizados",
      descricao:
        "A API concluiu a atualização das informações.",
      icon: <CheckCircle2 size={18} />,
      variant: "success",
    },
    {
      id: "jogos",
      hora: horario,
      titulo: `${jogos} ${
        jogos === 1
          ? "jogo monitorado"
          : "jogos monitorados"
      }`,
      descricao:
        "Eventos atualmente acompanhados pelo scanner.",
      icon: <RadioTower size={18} />,
      variant: "blue",
    },
    {
      id: "surebets",
      hora: horario,
      titulo: `${surebets} ${
        surebets === 1
          ? "surebet ativa"
          : "surebets ativas"
      }`,
      descricao:
        surebets > 0
          ? "Oportunidades disponíveis para análise."
          : "Nenhuma oportunidade ativa neste momento.",
      icon: <Target size={18} />,
      variant:
        surebets > 0
          ? "warning"
          : "muted",
    },
  ];

  return (
    <section className="recent-activity">
      <div className="recent-activity__header">
        <div>
          <span className="recent-activity__eyebrow">
            <Activity size={14} />
            Monitoramento
          </span>

          <h2>Atividade recente</h2>

          <p>
            Últimos eventos registrados pelo sistema.
          </p>
        </div>

        <div className="recent-activity__status">
          <span
            className="recent-activity__status-dot"
            aria-hidden="true"
          />

          Tempo real
        </div>
      </div>

      <div className="recent-activity__summary">
        <Clock3 size={17} />

        <div>
          <small>
            Última atualização
          </small>

          <strong>
            {formatarDataCompleta(
              ultimaAtualizacao,
            )}
          </strong>
        </div>
      </div>

      <div className="recent-activity__timeline">
        {atividades.map(
          (atividade, index) => (
            <article
              key={atividade.id}
              className={[
                "recent-activity__item",
                `recent-activity__item--${atividade.variant}`,
              ].join(" ")}
            >
              <div className="recent-activity__timeline-column">
                <span className="recent-activity__icon">
                  {atividade.icon}
                </span>

                {index <
                  atividades.length - 1 && (
                  <span
                    className="recent-activity__line"
                    aria-hidden="true"
                  />
                )}
              </div>

              <div className="recent-activity__content">
                <div className="recent-activity__item-header">
                  <strong>
                    {atividade.titulo}
                  </strong>

                  <time>
                    {atividade.hora}
                  </time>
                </div>

                <p>
                  {atividade.descricao}
                </p>
              </div>
            </article>
          ),
        )}
      </div>
    </section>
  );
}