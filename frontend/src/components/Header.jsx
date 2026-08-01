export default function Header({
  dashboard,
  atualizando,
  onAtualizar,
}) {
  function formatarData(data) {
    if (!data) {
      return "Não disponível";
    }

    const valor = new Date(data);

    if (Number.isNaN(valor.getTime())) {
      return "Não disponível";
    }

    return valor.toLocaleString("pt-BR");
  }

  return (
    <header className="header-dashboard">
      <div className="header-dashboard__conteudo">
        <div className="header-dashboard__titulo">
          <span className="header-tag">
            Painel Operacional
          </span>

          <div className="header-dashboard__linha-titulo">
            <h1>Dashboard</h1>

            <span className="header-dashboard__live">
              Live
            </span>
          </div>

          <p className="header-dashboard__descricao">
            Monitoramento de jogos, odds e oportunidades
            em tempo real.
          </p>

          <small className="header-dashboard__atualizacao">
            Última atualização:{" "}
            <strong>
              {formatarData(
                dashboard.ultima_atualizacao,
              )}
            </strong>
          </small>
        </div>

        <div className="header-status">
          <div className="status-box status-box--api">
            <span className="status-indicador online" />

            <div>
              <small>Serviço</small>
              <strong>API Online</strong>
            </div>
          </div>

          <div className="status-box">
            <div>
              <small>Monitorados</small>
              <strong>
                {dashboard.jogos ?? 0} jogos
              </strong>
            </div>
          </div>

          <div className="status-box">
            <div>
              <small>Oportunidades</small>
              <strong>
                {dashboard.surebets_ativas ?? 0} surebet(s)
              </strong>
            </div>
          </div>

          <button
            type="button"
            className="botao-atualizar"
            onClick={onAtualizar}
            disabled={atualizando}
          >
            <span aria-hidden="true">
              {atualizando ? "⟳" : "↻"}
            </span>

            {atualizando
              ? "Atualizando..."
              : "Atualizar agora"}
          </button>
        </div>
      </div>
    </header>
  );
}