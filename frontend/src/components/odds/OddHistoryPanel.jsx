import { Suspense, lazy } from "react";

const OddHistoryChart = lazy(() =>
  import("../charts/OddHistoryChart"),
);
import useOddHistory from "../../hooks/useOddHistory";
import "./OddHistoryPanel.css";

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

function calcularTendencia(historico) {
  if (!Array.isArray(historico) || historico.length < 2) {
    return {
      titulo: "Sem tendência",
      descricao: "Ainda não há pontos suficientes.",
      classe: "neutra",
    };
  }

  const primeiro = Number(historico[0]?.valor);
  const ultimo = Number(
    historico[historico.length - 1]?.valor,
  );

  if (
    !Number.isFinite(primeiro) ||
    !Number.isFinite(ultimo)
  ) {
    return {
      titulo: "Sem tendência",
      descricao: "Os dados do histórico são inválidos.",
      classe: "neutra",
    };
  }

  if (ultimo > primeiro) {
    return {
      titulo: "Tendência de alta",
      descricao: `A odd subiu de ${primeiro.toFixed(
        2,
      )} para ${ultimo.toFixed(2)}.`,
      classe: "alta",
    };
  }

  if (ultimo < primeiro) {
    return {
      titulo: "Tendência de queda",
      descricao: `A odd caiu de ${primeiro.toFixed(
        2,
      )} para ${ultimo.toFixed(2)}.`,
      classe: "queda",
    };
  }

  return {
    titulo: "Estável",
    descricao: "A odd permaneceu no mesmo valor.",
    classe: "neutra",
  };
}

export default function OddHistoryPanel({
  oddId,
  oddAtual,
  casa,
  resultado,
}) {
  const {
    historico,
    loading,
    error,
    atualizar,
  } = useOddHistory(oddId);

  const tendencia = calcularTendencia(historico);

  const ultimoRegistro =
    historico.length > 0
      ? historico[historico.length - 1]
      : null;

  if (!oddId) {
    return (
      <div className="odd-history-panel__empty">
        Selecione uma odd para visualizar o histórico.
      </div>
    );
  }

  return (
    <section className="odd-history-panel">
      <div className="odd-history-panel__summary">
        <article>
          <small>Casa</small>
          <strong>{casa ?? "Não informada"}</strong>
        </article>

        <article>
          <small>Resultado</small>
          <strong>{resultado ?? "Não informado"}</strong>
        </article>

        <article>
          <small>Odd atual</small>
          <strong>
            {Number(oddAtual ?? 0).toFixed(2)}
          </strong>
        </article>

        <article>
          <small>Registros</small>
          <strong>{historico.length}</strong>
        </article>
      </div>

      {loading && (
        <div className="odd-history-panel__message">
          Carregando histórico...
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
           <OddHistoryChart historico={historico} />
         </Suspense>

          <div
            className={[
              "odd-history-panel__trend",
              `odd-history-panel__trend--${tendencia.classe}`,
            ].join(" ")}
          >
            <small>Tendência</small>
            <strong>{tendencia.titulo}</strong>
            <p>{tendencia.descricao}</p>
          </div>

          <div className="odd-history-panel__updated">
            Último registro:{" "}
            <strong>
              {formatarData(ultimoRegistro?.data_hora)}
            </strong>
          </div>
        </>
      )}
    </section>
  );
}