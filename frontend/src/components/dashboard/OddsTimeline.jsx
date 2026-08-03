import {
  Activity,
  Clock,
  TrendingDown,
  TrendingUp,
} from "lucide-react";

import "./OddsTimeline.css";

function numero(valor) {
  const n = Number(valor);

  return Number.isFinite(n)
    ? n
    : 0;
}

function lista(valor) {
  return Array.isArray(valor)
    ? valor
    : [];
}

function formatarHorario(data) {
  if (!data) {
    return "--:--";
  }

  const d = new Date(data);

  if (Number.isNaN(d.getTime())) {
    return "--:--";
  }

  return d.toLocaleTimeString(
    "pt-BR",
    {
      hour: "2-digit",
      minute: "2-digit",
    },
  );
}

function obterCor(valor, minimo, maximo) {
  if (maximo === minimo) {
    return "timeline-point--neutral";
  }

  const percentual =
    (valor - minimo) /
    (maximo - minimo);

  if (percentual >= 0.66) {
    return "timeline-point--high";
  }

  if (percentual >= 0.33) {
    return "timeline-point--medium";
  }

  return "timeline-point--low";
}

export default function OddsTimeline({
  historico = [],
  titulo = "Timeline",
}) {
  const dados = lista(historico);

  if (dados.length === 0) {
    return (
      <section className="odds-timeline odds-timeline--empty">

        <Activity size={44} />

        <h3>
          Odds Timeline
        </h3>

        <p>
          Ainda não existe
          histórico suficiente.
        </p>

      </section>
    );
  }

  const valores =
    dados.map((item) =>
      numero(item.valor),
    );

  const minimo =
    Math.min(...valores);

  const maximo =
    Math.max(...valores);

  const primeiro =
    valores[0];

  const ultimo =
    valores[
      valores.length - 1
    ];

  const variacao =
    ultimo - primeiro;

  return (
    <section className="odds-timeline">

      <header className="timeline-header">

        <div>

          <small>
            Histórico
          </small>

          <h2>
            {titulo}
          </h2>

        </div>

        <div className="timeline-status">

          {variacao >= 0 ? (
            <TrendingUp
              size={18}
            />
          ) : (
            <TrendingDown
              size={18}
            />
          )}

          <strong>

            {variacao >= 0
              ? "+"
              : ""}

            {variacao.toFixed(2)}

          </strong>

        </div>

      </header>

      <div className="timeline-chart">

        {dados.map(
          (
            item,
            index,
          ) => {
            const valor =
              numero(
                item.valor,
              );

            return (
              <div
                key={
                  item.id ??
                  index
                }
                className="timeline-column"
              >

                <div
                  className={
                    "timeline-point " +
                    obterCor(
                      valor,
                      minimo,
                      maximo,
                    )
                  }
                  style={{
                    bottom:
                      `${
                        ((valor -
                          minimo) /
                          Math.max(
                            1,
                            maximo -
                              minimo,
                          )) *
                        100
                      }%`,
                  }}
                />

                <small>

                  {formatarHorario(
                    item.data_hora,
                  )}

                </small>

                <strong>

                  {valor.toFixed(
                    2,
                  )}

                </strong>

              </div>
            );
          },
        )}

      </div>

      <footer className="timeline-footer">

        <Clock size={16} />

        <span>

          Min:

          {" "}

          {minimo.toFixed(
            2,
          )}

        </span>

        <span>

          Máx:

          {" "}

          {maximo.toFixed(
            2,
          )}

        </span>

        <span>

          Atual:

          {" "}

          {ultimo.toFixed(
            2,
          )}

        </span>

      </footer>

    </section>
  );
}
