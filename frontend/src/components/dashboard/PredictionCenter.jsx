import {
  Activity,
  AlertTriangle,
  Brain,
  CheckCircle2,
  Clock3,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import "./PredictionCenter.css";

function numero(valor) {
  const n = Number(valor);

  return Number.isFinite(n)
    ? n
    : 0;
}

function texto(valor, padrao = "--") {
  if (
    valor === undefined ||
    valor === null ||
    valor === ""
  ) {
    return padrao;
  }

  return String(valor);
}

function corAcao(acao) {
  switch (acao) {
    case "EXECUTAR":
      return "success";

    case "MONITORAR":
      return "info";

    case "AGUARDAR":
      return "warning";

    case "DESCARTAR":
      return "danger";

    default:
      return "secondary";
  }
}

export default function PredictionCenter({
  prediction,
}) {
  if (!prediction) {
    return (
      <section className="prediction-center prediction-center--empty">
        <Brain size={42} />

        <h3>
          Prediction Center
        </h3>

        <p>
          Ainda não existem dados suficientes
          para gerar a previsão.
        </p>
      </section>
    );
  }

  const score = numero(
    prediction.prediction_score,
  );

  const largura = Math.max(
    0,
    Math.min(score, 100),
  );

  const positivos = Array.isArray(
    prediction.motivos_positivos,
  )
    ? prediction.motivos_positivos
    : [];

  const riscos = Array.isArray(
    prediction.riscos,
  )
    ? prediction.riscos
    : [];

  return (
    <section className="prediction-center">

      <header className="prediction-header">

        <div>

          <small>
            Inteligência Preditiva
          </small>

          <h2>
            Prediction Center
          </h2>

        </div>

        <div
          className={`prediction-action prediction-action--${corAcao(
            prediction.recommended_action,
          )}`}
        >
          {texto(
            prediction.recommended_action,
          )}
        </div>

      </header>

      <div className="prediction-score">

        <div>

          <small>
            Prediction Score
          </small>

          <strong>
            {score.toFixed(1)}

            <span>/100</span>

          </strong>

        </div>

        <Brain size={42} />

      </div>

      <div className="prediction-progress">

        <span
          style={{
            width: `${largura}%`,
          }}
        />

      </div>

      <div className="prediction-grid">

        <article>

          <ShieldCheck size={20} />

          <small>
            Sobrevivência
          </small>

          <strong>

            {numero(
              prediction.survival_probability,
            ).toFixed(1)}

            %

          </strong>

        </article>

        <article>

          <TrendingUp size={20} />

          <small>
            Chance de melhorar
          </small>

          <strong>

            {numero(
              prediction.improvement_probability,
            ).toFixed(1)}

            %

          </strong>

        </article>

        <article>

          <AlertTriangle size={20} />

          <small>
            Desaparecimento
          </small>

          <strong>

            {numero(
              prediction.disappearance_probability,
            ).toFixed(1)}

            %

          </strong>

        </article>

        <article>

          <Clock3 size={20} />

          <small>
            Vida estimada
          </small>

          <strong>

            {numero(
              prediction.estimated_lifetime_minutes,
            ).toFixed(0)}

            min

          </strong>

        </article>

      </div>

      <div className="prediction-info">

        <div>

          <small>
            Confiança
          </small>

          <strong>
            {texto(
              prediction.confidence,
            )}
          </strong>

        </div>

        <div>

          <small>
            Mercado
          </small>

          <strong>
            {texto(
              prediction.market_direction,
            )}
          </strong>

        </div>

      </div>

      <div className="prediction-description">

        <Sparkles size={18} />

        <p>
          {texto(
            prediction.reason,
          )}
        </p>

      </div>

      <div className="prediction-lists">

        <div>

          <h4>

            <CheckCircle2
              size={18}
            />

            Pontos positivos

          </h4>

          <ul>

            {positivos.map(
              (
                item,
                index,
              ) => (
                <li key={index}>
                  {item}
                </li>
              ),
            )}

          </ul>

        </div>

        <div>

          <h4>

            <Activity
              size={18}
            />

            Atenção

          </h4>

          <ul>

            {riscos.map(
              (
                item,
                index,
              ) => (
                <li key={index}>
                  {item}
                </li>
              ),
            )}

          </ul>

        </div>

      </div>

      <footer className="prediction-footer">

        <small>

          {texto(
            prediction.aviso,
          )}

        </small>

      </footer>

    </section>
  );
}