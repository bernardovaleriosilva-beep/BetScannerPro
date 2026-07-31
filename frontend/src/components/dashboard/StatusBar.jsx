import "./StatusBar.css";

function StatusItem({ titulo, online, detalhe }) {
  return (
    <div className="status-item">
      <span
        className={`status-indicator ${
          online ? "status-online" : "status-offline"
        }`}
      />

      <div>
        <small>{titulo}</small>
        <strong>{online ? "Online" : "Offline"}</strong>

        {detalhe && <span>{detalhe}</span>}
      </div>
    </div>
  );
}

export default function StatusBar({
  apiOnline,
  scannerOnline,
  bancoOnline,
  frontendOnline = true,
}) {
  return (
    <section className="status-bar">
      <StatusItem titulo="API" online={apiOnline} />

      <StatusItem
        titulo="Scanner"
        online={scannerOnline}
      />

      <StatusItem
        titulo="Banco"
        online={bancoOnline}
      />

      <StatusItem
        titulo="Frontend"
        online={frontendOnline}
      />
    </section>
  );
}