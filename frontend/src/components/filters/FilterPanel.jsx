import "./FilterPanel.css";
import { useState } from "react";

export default function FilterPanel({
  onApply,
}) {
  const [lucro, setLucro] = useState(0);
  const [score, setScore] = useState(0);
  const [mercado, setMercado] = useState("");

  function aplicar() {
    onApply({
      lucro,
      score,
      mercado,
    });
  }

  function limpar() {
    setLucro(0);
    setScore(0);
    setMercado("");

    onApply({
      lucro: 0,
      score: 0,
      mercado: "",
    });
  }

  return (
    <section className="filter-panel">

      <div className="filter-header">
        <h2>🔍 Filtros Inteligentes</h2>
      </div>

      <div className="filter-grid">

        <label>

          Lucro mínimo

          <input
            type="number"
            value={lucro}
            onChange={(e)=>
              setLucro(Number(e.target.value))
            }
          />

        </label>

        <label>

          Opportunity Score

          <input
            type="number"
            value={score}
            onChange={(e)=>
              setScore(Number(e.target.value))
            }
          />

        </label>

        <label>

          Mercado

          <select
            value={mercado}
            onChange={(e)=>
              setMercado(e.target.value)
            }
          >

            <option value="">
              Todos
            </option>

            <option value="h2h">
              H2H
            </option>

          </select>

        </label>

      </div>

      <div className="filter-actions">

        <button
          onClick={aplicar}
        >
          Aplicar
        </button>

        <button
          className="secondary"
          onClick={limpar}
        >
          Limpar
        </button>

      </div>

    </section>
  );
}