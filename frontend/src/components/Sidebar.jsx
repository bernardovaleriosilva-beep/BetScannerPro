const itensMenu = [
  {
    id: "dashboard",
    icone: "▦",
    texto: "Dashboard",
    ativo: true,
  },
  {
    id: "jogos",
    icone: "⚽",
    texto: "Jogos",
  },
  {
    id: "surebets",
    icone: "◎",
    texto: "Surebets",
  },
  {
    id: "historico",
    icone: "↗",
    texto: "Histórico",
  },
  {
    id: "alertas",
    icone: "◉",
    texto: "Alertas",
  },
  {
    id: "casas",
    icone: "⌂",
    texto: "Casas",
  },
];

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="sidebar-logo-icone">
          B
        </div>

        <div>
          <strong>BetScanner</strong>
          <span>Pro</span>
        </div>
      </div>

      <nav
        className="sidebar-menu"
        aria-label="Menu principal"
      >
        {itensMenu.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`sidebar-item ${
              item.ativo ? "ativo" : ""
            }`}
          >
            <span
              className="sidebar-item-icone"
              aria-hidden="true"
            >
              {item.icone}
            </span>

            <span>{item.texto}</span>

            {!item.ativo && (
              <small>Em breve</small>
            )}
          </button>
        ))}
      </nav>

      <div className="sidebar-rodape">
        <div className="scanner-status">
          <span className="scanner-status-indicador" />

          <div>
            <strong>Scanner ativo</strong>
            <span>Monitoramento online</span>
          </div>
        </div>

        <button
          type="button"
          className="sidebar-configuracoes"
        >
          <span aria-hidden="true">⚙</span>
          Configurações
        </button>
      </div>
    </aside>
  );
}