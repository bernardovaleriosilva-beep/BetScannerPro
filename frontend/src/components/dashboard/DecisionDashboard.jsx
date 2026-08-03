import {
  Brain,
  CheckCircle2,
  AlertTriangle,
  Shield,
  Target,
  TrendingUp,
  Activity,
} from "lucide-react";

import "./DecisionDashboard.css";

function numero(valor) {
  const n = Number(valor);
  return Number.isFinite(n) ? n : 0;
}

function texto(valor, padrao = "Sem dados") {
  return valor ?? padrao;
}

function corPrioridade(prioridade) {
  switch ((prioridade ?? "").toUpperCase()) {
    case "ALTA":
      return "success";

    case "MEDIA":
      return "warning";

    case "BAIXA":
      return "danger";

    default:
      return "info";
  }
}

export default function DecisionDashboard({
  surebet,
}) {
  if (!surebet) {
    return (
      <section className="decision-dashboard decision-dashboard--empty">
        <Brain size={44} />

        <h3>Decision Center</h3>

        <p>
          Nenhuma oportunidade disponível.
        </p>
      </section>
    );
  }

  const decision =
    surebet.decision ?? {};

  const opportunity =
    surebet.opportunity_intelligence ??
    {};

  const intelligence =
    surebet.surebet_intelligence ??
    {};

  const classe =
    corPrioridade(
      decision.prioridade,
    );

  return (
    <section className="decision-dashboard">

      <header className="decision-header">

        <div>

          <small>
            Decision Center
          </small>

          <h2>
            {texto(
              decision.acao,
            )}
          </h2>

        </div>

        <div
          className={
            "decision-priority decision-priority--" +
            classe
          }
        >
          {texto(
            decision.prioridade,
          )}
        </div>

      </header>

      <div className="decision-score">

        <article>

          <Target size={18} />

          <small>
            Decision
          </small>

          <strong>
            {numero(
              surebet.decision_score,
            ).toFixed(0)}
          </strong>

        </article>

        <article>

          <TrendingUp size={18} />

          <small>
            Opportunity
          </small>

          <strong>
            {numero(
              surebet.opportunity_score,
            ).toFixed(0)}
          </strong>

        </article>

        <article>

          <Activity size={18} />

          <small>
            Surebet AI
          </small>

          <strong>
            {numero(
              intelligence.score,
            ).toFixed(0)}
          </strong>

        </article>

      </div>

      <div className="decision-body">

        <div className="decision-column">

          <h4>

            <CheckCircle2
              size={16}
            />

            Pontos fortes

          </h4>

          <ul>

            {(surebet.motivos_prioridade ??
              []).map((motivo) => (
              <li key={motivo}>
                {motivo}
              </li>
            ))}

            {(opportunity.motivos ??
              []).map((motivo) => (
              <li key={motivo}>
                {motivo}
              </li>
            ))}

          </ul>

        </div>

        <div className="decision-column">

          <h4>

            <AlertTriangle
              size={16}
            />

            Alertas

          </h4>

          <ul>

            {(surebet.alertas ??
              []).map((alerta) => (
              <li key={alerta}>
                {alerta}
              </li>
            ))}

          </ul>

        </div>

      </div>

      <footer className="decision-footer">

        <Shield size={18} />

        <div>

          <strong>
            {texto(
              decision.motivo,
            )}
          </strong>

          <span>

            Confiança

            {" "}

            {numero(
              decision.confianca,
            ).toFixed(1)}

            %

          </span>

        </div>

      </footer>

    </section>
  );
}