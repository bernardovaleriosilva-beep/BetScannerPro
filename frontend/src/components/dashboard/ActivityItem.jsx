function obterConfiguracao(tipo) {
  const configuracoes = {
    success: {
      icone: "✓",
      classe: "activity-item--success",
    },
    warning: {
      icone: "!",
      classe: "activity-item--warning",
    },
    danger: {
      icone: "×",
      classe: "activity-item--danger",
    },
    info: {
      icone: "i",
      classe: "activity-item--info",
    },
  };

  return configuracoes[tipo] ?? configuracoes.info;
}

function formatarHorario(data) {
  const valor = new Date(data);

  if (Number.isNaN(valor.getTime())) {
    return "--:--";
  }

  return valor.toLocaleTimeString("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export default function ActivityItem({ activity }) {
  const configuracao = obterConfiguracao(
    activity.type,
  );

  return (
    <article
      className={[
        "activity-feed-item",
        configuracao.classe,
      ].join(" ")}
    >
      <div
        className="activity-feed-item__icon"
        aria-hidden="true"
      >
        {configuracao.icone}
      </div>

      <div className="activity-feed-item__content">
        <div className="activity-feed-item__header">
          <strong>{activity.title}</strong>

          <time dateTime={activity.createdAt}>
            {formatarHorario(activity.createdAt)}
          </time>
        </div>

        {activity.message && (
          <p>{activity.message}</p>
        )}
      </div>
    </article>
  );
}