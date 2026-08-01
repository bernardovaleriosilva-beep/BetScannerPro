import { useEffect, useState } from "react";

import "./FilterPanel.css";

const DEBOUNCE_MS = 500;

export default function FilterPanel({
  filtros,
  onApply,
  refreshing = false,
  totalResultados = 0,
}) {
  const [lucro, setLucro] = useState(
    Number(filtros?.lucro ?? 0),
  );

  const [score, setScore] = useState(
    Number(filtros?.score ?? 0),
  );

  const [mercado, setMercado] = useState(
    filtros?.mercado ?? "",
  );

  useEffect(() => {
    const timer = window.setTimeout(() => {
      onApply({
        lucro,
        score,
        mercado,
      });
    }, DEBOUNCE_MS);

    return () => {
      window.clearTimeout(timer);
    };
  }, [
    lucro,
    score,
    mercado,
    onApply,
  ]);

  function limpar() {
    setLucro(0);
    setScore(0);
    setMercado("");
  }

  const possuiFiltros =
    lucro > 0 ||
    score > 0 ||
    Boolean(mercado);

  return (
    <section className="filter-panel">
      <div className="filter-header">
        <div>
          <span className="filter-eyebrow">
            Busca personalizada
          </span>

          <h2>🔍 Filtros Inteligentes</h2>
        </div>

        <div className="filter-status">
          {refreshing
            ? "Atualizando..."
            : `${totalResultados} ${
                totalResultados === 1
                  ? "oportunidade"
                  : "oportunidades"
              }`}
        </div>
      </div>

      <div className="filter-grid">
        <label>
          <span>Lucro mínimo</span>

          <div className="filter-input-group">
            <input
              type="number"
              min="0"
              step="0.1"
              value={lucro}
              onChange={(event) => {
                const valor = Number(
                  event.target.value,
                );

                setLucro(
                  Number.isFinite(valor)
                    ? Math.max(0, valor)
                    : 0,
                );
              }}
            />

            <span>%</span>
          </div>
        </label>

        <label>
          <span>Opportunity Score</span>

          <select
            value={score}
            onChange={(event) =>
              setScore(
                Number(event.target.value),
              )
            }
          >
            <option value={0}>Todos</option>
            <option value={20}>20 ou mais</option>
            <option value={40}>40 ou mais</option>
            <option value={60}>60 ou mais</option>
            <option value={80}>80 ou mais</option>
            <option value={90}>90 ou mais</option>
            <option value={100}>100</option>
          </select>
        </label>

        <label>
          <span>Mercado</span>

          <select
            value={mercado}
            onChange={(event) =>
              setMercado(event.target.value)
            }
          >
            <option value="">Todos</option>
            <option value="h2h">H2H</option>
            <option value="h2h_lay">
              H2H Lay
            </option>
          </select>
        </label>
      </div>

      <div className="filter-footer">
        <div className="filter-auto-apply">
          <span
            className={[
              "filter-auto-apply__indicator",
              refreshing
                ? "filter-auto-apply__indicator--loading"
                : "",
            ].join(" ")}
          />

          <span>
            {refreshing
              ? "Aplicando filtros..."
              : "Atualização automática ativada"}
          </span>
        </div>

        <button
          type="button"
          className="secondary"
          onClick={limpar}
          disabled={!possuiFiltros}
        >
          ✕ Limpar todos os filtros
        </button>
      </div>
    </section>
  );
}