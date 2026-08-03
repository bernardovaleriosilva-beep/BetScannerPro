import {
  Activity,
  AlertTriangle,
  Clock,
  Minus,
  TrendingDown,
  TrendingUp,
} from "lucide-react";

import {
  prepararHeatmap,
} from "../../services/heatmapService";

import "./OddsHeatMap.css";

function formatarData(valor) {
  if (!valor) {
    return "Não disponível";
  }

  const data = new Date(valor);

  if (Number.isNaN(data.getTime())) {
    return "Não disponível";
  }

  return data.toLocaleString(
    "pt-BR",
  );
}

function obterIconeTrend(direcao) {
  switch (
    String(direcao).toUpperCase()
  ) {
    case "SUBINDO":
      return <TrendingUp size={18} />;

    case "CAINDO":
      return <TrendingDown size={18} />;

    default:
      return <Minus size={18} />;
  }
}

function obterClasseTrend(
  statusVisual,
) {
  switch (statusVisual) {
    case "up":
      return "heatmap-row--up";

    case "down":
      return "heatmap-row--down";

    default:
      return "heatmap-row--neutral";
  }
}

export default function OddsHeatMap({
  surebet,
}) {
  const {
    dados,
    resumo,
  } = prepararHeatmap(
    surebet,
  );

  if (!surebet || dados.length === 0) {
    return (
      <section className="odds-heatmap odds-heatmap--empty">
        <Activity size={46} />

        <h3>Odds Heat Map</h3>

        <p>
          Nenhuma informação de odds
          disponível.
        </p>
      </section>
    );
  }

  return (
    <section className="odds-heatmap">
      <header className="heatmap-header">
        <div>
          <small>Heat Map</small>

          <h2>
            Movimento das Odds
          </h2>
        </div>

        <div className="heatmap-total">
          {resumo.total} Odds
        </div>
      </header>

      <div className="heatmap-summary">
        <article className="heatmap-summary__item heatmap-summary__item--up">
          <TrendingUp size={16} />

          <div>
            <small>Subindo</small>

            <strong>
              {resumo.subindo}
            </strong>
          </div>
        </article>

        <article className="heatmap-summary__item heatmap-summary__item--down">
          <TrendingDown size={16} />

          <div>
            <small>Caindo</small>

            <strong>
              {resumo.caindo}
            </strong>
          </div>
        </article>

        <article className="heatmap-summary__item heatmap-summary__item--neutral">
          <Minus size={16} />

          <div>
            <small>Estáveis</small>

            <strong>
              {resumo.estaveis}
            </strong>
          </div>
        </article>

        <article className="heatmap-summary__item heatmap-summary__item--alert">
          <AlertTriangle size={16} />

          <div>
            <small>Alertas</small>

            <strong>
              {resumo.alertas}
            </strong>
          </div>
        </article>
      </div>

      <div className="heatmap-table">
        <div className="heatmap-table__head">
          <span>Casa</span>
          <span>Resultado</span>
          <span>Odd</span>
          <span>Trend</span>
        </div>

        {dados.map((item) => (
          <div
            key={item.id}
            className={[
              "heatmap-row",
              obterClasseTrend(
                item.statusVisual,
              ),
            ].join(" ")}
          >
            <div className="heatmap-row__house">
              <strong>
                {item.casa}
              </strong>

              <small>
                {item.mercado}
              </small>
            </div>

            <div className="heatmap-row__result">
              <strong>
                {item.resultado}
              </strong>

              <small>
                Snapshot:{" "}
                {item.valorSnapshot.toFixed(
                  2,
                )}
              </small>
            </div>

            <div className="heatmap-row__odd">
              <strong>
                {item.valorAtual.toFixed(
                  2,
                )}
              </strong>

              <small>
                Variação:{" "}
                {item.variacaoAbsoluta >= 0
                  ? "+"
                  : ""}
                {item.variacaoAbsoluta.toFixed(
                  2,
                )}
              </small>
            </div>

            <div className="heatmap-trend">
              {obterIconeTrend(
                item.direcao,
              )}

              <div>
                <strong>
                  {item.direcao}
                </strong>

                <small>
                  Força:{" "}
                  {item.forca.toFixed(1)}
                </small>
              </div>
            </div>

            <div className="heatmap-row__details">
              <span>
                Trend score:{" "}
                {item.trendScore.toFixed(
                  0,
                )}
              </span>

              <span>
                Histórico:{" "}
                {item.quantidadeRegistros}
              </span>

              <span>
                Atualizado:{" "}
                {formatarData(
                  item.ultimaAtualizacao,
                )}
              </span>
            </div>
          </div>
        ))}
      </div>

      <footer className="heatmap-footer">
        <Clock size={16} />

        <span>
          Força média:{" "}
          {resumo.forcaMedia.toFixed(1)}
        </span>
      </footer>
    </section>
  );
}