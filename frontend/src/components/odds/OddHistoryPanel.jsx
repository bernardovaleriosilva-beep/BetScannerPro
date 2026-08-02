import { Suspense, lazy } from "react";
import {
  Activity,
  ArrowDown,
  ArrowUp,
  BarChart3,
  Clock3,
  Gauge,
  Minus,
  RefreshCw,
} from "lucide-react";

import useOddAnalysis from "../../hooks/useOddAnalysis";
import "./OddHistoryPanel.css";

const OddHistoryChart = lazy(() =>
  import("../charts/OddHistoryChart"),
);

function formatarNumero(
  valor,
  casasDecimais = 2,
) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0,00";
  }

  return numero.toLocaleString("pt-BR", {
    minimumFractionDigits: casasDecimais,
    maximumFractionDigits: casasDecimais,
  });
}

function formatarPercentual(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0,00%";
  }

  const prefixo =
    numero > 0
      ? "+"
      : "";

  return `${prefixo}${formatarNumero(numero)}%`;
}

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

function formatarTempo(segundos) {
  const total = Number(segundos);

  if (!Number.isFinite(total)) {
    return "Não disponível";
  }

  if (total < 60) {
    return `${Math.round(total)}s`;
  }

  if (total < 3_600) {
    return `${Math.round(total / 60)}min`;
  }

  if (total < 86_400) {
    return `${Math.round(total / 3_600)}h`;
  }

  return `${Math.round(total / 86_400)}d`;
}

function obterTendencia(tendencia) {
  const valor = String(
    tendencia ?? "ESTAVEL",
  ).toUpperCase();

  if (valor === "ALTA") {
    return {
      titulo: "Tendência de alta",
      descricao:
        "O valor atual está acima do primeiro registro.",
      classe: "alta",
      icon: <ArrowUp size={19} />,
    };
  }

  if (valor === "BAIXA") {
    return {
      titulo: "Tendência de queda",
      descricao:
        "O valor atual está abaixo do primeiro registro.",
      classe: "queda",
      icon: <ArrowDown size={19} />,
    };
  }

  return {
    titulo: "Tendência estável",
    descricao:
      "Não foi identificada variação relevante.",
    classe: "neutra",
    icon: <Minus size={19} />,
  };
}

function obterVolatilidade(nivel) {
  const valor = String(
    nivel ?? "SEM_DADOS",
  ).toUpperCase();

  const nomes = {
    BAIXA: "Baixa",
    MEDIA: "Média",
    ALTA: "Alta",
    SEM_DADOS: "Sem dados",
  };

  return nomes[valor] ?? "Sem dados";
}

export default function OddHistoryPanel({
  oddId,
  oddAtual,
  casa,
  resultado,
}) {
  const {
    odd,
    historico,
    estatisticas,
    loading,
    error,
    atualizar,
  } = useOddAnalysis(oddId);

  if (!oddId) {
    return (
      <div className="odd-history-panel__empty">
        <BarChart3 size={30} />

        <strong>
          Nenhuma odd selecionada
        </strong>

        <p>
          Selecione uma odd para visualizar
          o histórico e as análises temporais.
        </p>
      </div>
    );
  }

  const valorAtual =
    odd?.valor_atual ??
    oddAtual ??
    0;

  const casaExibida =
    odd?.casa ??
    casa ??
    "Não informada";

  const resultadoExibido =
    odd?.resultado ??
    resultado ??
    "Não informado";

  const tendencia = obterTendencia(
    estatisticas?.tendencia,
  );

  const volatilidade =
    estatisticas?.volatilidade ?? {};

  const ultimaAtualizacao =
    estatisticas?.ultima_atualizacao ??
    odd?.ultima_atualizacao;

  return (
    <section className="odd-history-panel">
      <div className="odd-history-panel__header">
        <div>
          <span className="odd-history-panel__eyebrow">
            <Activity size={14} />
            Analytics temporal
          </span>

          <h2>Histórico da odd</h2>

          <p>
            Evolução, tendência e volatilidade
            da cotação selecionada.
          </p>
        </div>

        <button
          type="button"
          className="odd-history-panel__refresh"
          onClick={atualizar}
          disabled={loading}
        >
          <RefreshCw
            size={16}
            className={
              loading
                ? "odd-history-panel__refresh-icon--loading"
                : ""
            }
          />

          Atualizar
        </button>
      </div>

      <div className="odd-history-panel__summary">
        <article>
          <small>Casa</small>
          <strong>{casaExibida}</strong>
        </article>

        <article>
          <small>Resultado</small>
          <strong>{resultadoExibido}</strong>
        </article>

        <article>
          <small>Odd atual</small>
          <strong>
            {formatarNumero(valorAtual)}
          </strong>
        </article>

        <article>
          <small>Registros</small>
          <strong>{historico.length}</strong>
        </article>
      </div>

      {loading && (
        <div className="odd-history-panel__message">
          Carregando análise da odd...
        </div>
      )}

      {!loading && error && (
        <div className="odd-history-panel__error">
          <p>{error}</p>

          <button
            type="button"
            onClick={atualizar}
          >
            Tentar novamente
          </button>
        </div>
      )}

      {!loading && !error && (
        <>
          <Suspense
            fallback={
              <div className="odd-history-panel__message">
                Carregando gráfico...
              </div>
            }
          >
            <OddHistoryChart
              historico={historico}
            />
          </Suspense>

          <div className="odd-history-panel__metrics">
            <article>
              <span className="odd-history-panel__metric-icon odd-history-panel__metric-icon--success">
                <ArrowUp size={18} />
              </span>

              <div>
                <small>Maior odd</small>

                <strong>
                  {formatarNumero(
                    estatisticas?.maior_odd,
                  )}
                </strong>
              </div>
            </article>

            <article>
              <span className="odd-history-panel__metric-icon odd-history-panel__metric-icon--danger">
                <ArrowDown size={18} />
              </span>

              <div>
                <small>Menor odd</small>

                <strong>
                  {formatarNumero(
                    estatisticas?.menor_odd,
                  )}
                </strong>
              </div>
            </article>

            <article>
              <span className="odd-history-panel__metric-icon odd-history-panel__metric-icon--blue">
                <BarChart3 size={18} />
              </span>

              <div>
                <small>Variação</small>

                <strong>
                  {formatarPercentual(
                    estatisticas
                      ?.variacao_percentual,
                  )}
                </strong>
              </div>
            </article>

            <article>
              <span className="odd-history-panel__metric-icon odd-history-panel__metric-icon--purple">
                <RefreshCw size={18} />
              </span>

              <div>
                <small>Alterações</small>

                <strong>
                  {estatisticas
                    ?.quantidade_mudancas ?? 0}
                </strong>
              </div>
            </article>
          </div>

          <div className="odd-history-panel__analysis-grid">
            <article
              className={[
                "odd-history-panel__trend",
                `odd-history-panel__trend--${tendencia.classe}`,
              ].join(" ")}
            >
              <span className="odd-history-panel__analysis-icon">
                {tendencia.icon}
              </span>

              <div>
                <small>Tendência</small>

                <strong>
                  {tendencia.titulo}
                </strong>

                <p>
                  {tendencia.descricao}
                </p>
              </div>
            </article>

            <article className="odd-history-panel__volatility">
              <span className="odd-history-panel__analysis-icon">
                <Gauge size={19} />
              </span>

              <div>
                <small>Volatilidade</small>

                <strong>
                  {obterVolatilidade(
                    volatilidade.nivel,
                  )}
                </strong>

                <p>
                  Variação relativa de{" "}
                  {formatarPercentual(
                    volatilidade
                      .variacao_relativa,
                  )}.
                </p>
              </div>
            </article>
          </div>

          <div className="odd-history-panel__updated">
            <Clock3 size={16} />

            <div>
              <small>
                Última atualização
              </small>

              <strong>
                {formatarData(
                  ultimaAtualizacao,
                )}
              </strong>

              <span>
                Há{" "}
                {formatarTempo(
                  estatisticas
                    ?.segundos_desde_atualizacao,
                )}
              </span>
            </div>
          </div>
        </>
      )}
    </section>
  );
}