import { useFavorites } from "../../context/FavoritesContext";

import "./FavoritesPanel.css";

function formatarPercentual(valor) {
  const numero = Number(valor);

  if (!Number.isFinite(numero)) {
    return "0,00";
  }

  return numero.toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export default function FavoritesPanel() {
  const {
    listaFavoritos,
    totalFavoritos,
    alternarFavorito,
    removerTodosFavoritos,
  } = useFavorites();

  return (
    <section className="favorites-panel">
      <div className="favorites-panel__header">
        <div>
          <span className="favorites-panel__eyebrow">
            Watchlist pessoal
          </span>

          <h2>⭐ Favoritos</h2>
        </div>

        <span className="favorites-panel__count">
          {totalFavoritos}{" "}
          {totalFavoritos === 1
            ? "favorito"
            : "favoritos"}
        </span>
      </div>

      {listaFavoritos.length === 0 ? (
        <div className="favorites-panel__empty">
          <strong>Nenhuma oportunidade favorita.</strong>

          <span>
            Clique na estrela de uma surebet para adicioná-la aqui.
          </span>
        </div>
      ) : (
        <>
          <div className="favorites-panel__list">
            {listaFavoritos.map((favorito) => (
              <article
                className="favorites-panel__item"
                key={favorito.id}
              >
                <div className="favorites-panel__item-main">
                  <span className="favorites-panel__market">
                    {favorito.mercado ?? "Mercado não informado"}
                  </span>

                  <strong>
                    {favorito.jogo ??
                      "Oportunidade favoritada"}
                  </strong>

                  <small>
                    Score{" "}
                    {favorito.opportunity_score ?? 0}
                    {" • "}
                    Lucro +
                    {formatarPercentual(
                      favorito.lucro_percentual,
                    )}
                    %
                  </small>
                </div>

                <button
                  type="button"
                  className="favorites-panel__remove"
                  onClick={() =>
                    alternarFavorito(favorito.id)
                  }
                  aria-label="Remover dos favoritos"
                  title="Remover dos favoritos"
                >
                  ★
                </button>
              </article>
            ))}
          </div>

          <button
            type="button"
            className="favorites-panel__clear"
            onClick={removerTodosFavoritos}
          >
            Limpar todos os favoritos
          </button>
        </>
      )}
    </section>
  );
}