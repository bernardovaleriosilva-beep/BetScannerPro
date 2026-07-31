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

export default function RecentActivity({
  ultimaAtualizacao,
  quantidadeJogos,
  quantidadeSurebets,
}) {
  const atividades = [
    {
      id: "scanner",
      hora: formatarHorario(ultimaAtualizacao),
      titulo: "Dados sincronizados com a API",
    },
    {
      id: "jogos",
      hora: formatarHorario(ultimaAtualizacao),
      titulo: `${quantidadeJogos ?? 0} jogos monitorados`,
    },
    {
      id: "surebets",
      hora: formatarHorario(ultimaAtualizacao),
      titulo: `${quantidadeSurebets ?? 0} surebet(s) ativa(s)`,
    },
  ];

  return (
    <section className="recent-activity">
      <h2>🕒 Atividade recente</h2>

      <div className="activity-list">
        {atividades.map((atividade) => (
          <div
            key={atividade.id}
            className="activity-item"
          >
            <span className="activity-time">
              {atividade.hora}
            </span>

            <span className="activity-title">
              {atividade.titulo}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}