export default function Header({
  dashboard,
  atualizando,
  onAtualizar,
}) {
  function formatarData(data) {
    if (!data) {
      return "Não disponível";
    }

    return new Date(data).toLocaleString("pt-BR");
  }

  return (
    <header className="header-dashboard">
      <div>
        <span className="header-tag">
          Painel Operacional
        </span>

        <h1>Dashboard</h1>

        <small>
          Última atualização:
          {" "}
          {formatarData(
            dashboard.ultima_atualizacao,
          )}
        </small>
      </div>

      <div className="header-status">
        <div className="status-box">
          <span className="status-indicador online" />

          <div>
            <strong>API</strong>
            <small>Online</small>
          </div>
        </div>

        <div className="status-box">
          <strong>
            {dashboard.jogos ?? 0}
          </strong>

          <small>Jogos</small>
        </div>

        <div className="status-box">
          <strong>
            {dashboard.surebets_ativas ?? 0}
          </strong>

          <small>Surebets</small>
        </div>

        <button
          className="botao-atualizar"
          onClick={onAtualizar}
          disabled={atualizando}
        >
          {atualizando
            ? "Atualizando..."
            : "Atualizar"}
        </button>
      </div>
    </header>
  );
}