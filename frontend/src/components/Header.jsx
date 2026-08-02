import {
  Activity,
  Clock3,
  RefreshCw,
  ShieldCheck,
  Target,
} from "lucide-react";

import Button from "../ui/Button";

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
            <Activity size={14} />
            Painel Operacional
          </span>

          <div className="header-dashboard__linha-titulo">
            <h1>Dashboard</h1>

            <span className="header-dashboard__live">
              <span
                className="header-dashboard__live-dot"
                aria-hidden="true"
              />

              Ao vivo
            </span>
          </div>

          <p className="header-dashboard__descricao">
            Monitoramento de jogos, odds e oportunidades
            em tempo real.
          </p>

          <div className="header-dashboard__atualizacao">
            <Clock3 size={15} />

            <span>
              Última atualização:{" "}
              <strong>
                {formatarData(
                  dashboard?.ultima_atualizacao,
                )}
              </strong>
            </span>
          </div>
        </div>

        <div className="header-status">
          <div className="status-box status-box--api">
            <div className="status-box__icone">
              <ShieldCheck size={19} />
            </div>

            <div>
              <small>Serviço</small>
              <strong>API Online</strong>
            </div>

            <span
              className="status-indicador online"
              aria-label="API online"
            />
          </div>

          <div className="status-box">
            <div className="status-box__icone">
              <Activity size={19} />
            </div>

            <div>
              <small>Monitorados</small>

              <strong>
                {dashboard?.jogos ?? 0} jogos
              </strong>
            </div>
          </div>

          <div className="status-box">
            <div className="status-box__icone">
              <Target size={19} />
            </div>

            <div>
              <small>Oportunidades</small>

              <strong>
                {dashboard?.surebets_ativas ?? 0}{" "}
                {dashboard?.surebets_ativas === 1
                  ? "surebet"
                  : "surebets"}
              </strong>
            </div>
          </div>

          <Button
            type="button"
            className="header-dashboard__refresh"
            onClick={onAtualizar}
            disabled={atualizando}
            aria-label={
              atualizando
                ? "Atualizando dashboard"
                : "Atualizar dashboard"
            }
          >
            <RefreshCw
              size={18}
              className={
                atualizando
                  ? "header-dashboard__refresh-icon--loading"
                  : ""
              }
            />

            {atualizando
              ? "Atualizando..."
              : "Atualizar agora"}
          </Button>
        </div>
      </div>
    </header>
  );
}