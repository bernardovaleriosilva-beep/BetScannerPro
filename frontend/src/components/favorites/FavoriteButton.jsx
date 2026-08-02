import { useFavorites } from "../../context/FavoritesContext";

import "./FavoriteButton.css";

export default function FavoriteButton({
  id,
  dados,
}) {
  const {
    estaFavorito,
    alternarFavorito,
  } = useFavorites();

  const favorito = estaFavorito(id);

  return (
    <button
      type="button"
      className={[
        "favorite-button",
        favorito
          ? "favorite-button--active"
          : "",
      ].join(" ")}
      onClick={() =>
        alternarFavorito(id, dados)
      }
      title={
        favorito
          ? "Remover dos favoritos"
          : "Adicionar aos favoritos"
      }
      aria-pressed={favorito}
    >
      {favorito ? "★" : "☆"}
    </button>
  );
}