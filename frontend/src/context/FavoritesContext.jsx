import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

const FavoritesContext = createContext(null);

const STORAGE_KEY = "betscannerpro:favoritos";

function carregarFavoritosSalvos() {
  try {
    const dados = localStorage.getItem(
      STORAGE_KEY,
    );

    if (!dados) {
      return {
        favoritos: [],
        detalhes: {},
      };
    }

    const json = JSON.parse(dados);

    return {
      favoritos: Array.isArray(json.favoritos)
        ? json.favoritos
        : [],
      detalhes:
        json.detalhes &&
        typeof json.detalhes === "object"
          ? json.detalhes
          : {},
    };
  } catch (erro) {
    console.error(
      "Erro ao carregar favoritos:",
      erro,
    );

    return {
      favoritos: [],
      detalhes: {},
    };
  }
}

export function FavoritesProvider({
  children,
}) {
  const dadosIniciais = useMemo(
    () => carregarFavoritosSalvos(),
    [],
  );

  const [favoritos, setFavoritos] =
    useState(dadosIniciais.favoritos);

  const [
    favoritosDetalhes,
    setFavoritosDetalhes,
  ] = useState(dadosIniciais.detalhes);

  useEffect(() => {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          favoritos,
          detalhes: favoritosDetalhes,
        }),
      );
    } catch (erro) {
      console.error(
        "Erro ao salvar favoritos:",
        erro,
      );
    }
  }, [
    favoritos,
    favoritosDetalhes,
  ]);

  const estaFavorito = useCallback(
    (id) => favoritos.includes(id),
    [favoritos],
  );

  const alternarFavorito = useCallback(
    (id, dados = null) => {
      if (id == null) {
        return;
      }

      setFavoritos((atuais) => {
        const existe = atuais.includes(id);

        if (existe) {
          setFavoritosDetalhes(
            (detalhesAtuais) => {
              const copia = {
                ...detalhesAtuais,
              };

              delete copia[id];

              return copia;
            },
          );

          return atuais.filter(
            (item) => item !== id,
          );
        }

        if (dados) {
          setFavoritosDetalhes(
            (detalhesAtuais) => ({
              ...detalhesAtuais,
              [id]: {
                ...dados,
                id,
                favoritadoEm:
                  new Date().toISOString(),
              },
            }),
          );
        }

        return [...atuais, id];
      });
    },
    [],
  );

  const atualizarDetalhesFavorito =
    useCallback((id, dados) => {
      if (
        id == null ||
        !dados ||
        typeof dados !== "object"
      ) {
        return;
      }

      setFavoritosDetalhes(
        (detalhesAtuais) => ({
          ...detalhesAtuais,
          [id]: {
            ...detalhesAtuais[id],
            ...dados,
            id,
          },
        }),
      );
    }, []);

  const removerTodosFavoritos =
    useCallback(() => {
      setFavoritos([]);
      setFavoritosDetalhes({});
    }, []);

  const listaFavoritos = useMemo(
    () =>
      favoritos.map(
        (id) =>
          favoritosDetalhes[id] ?? {
            id,
          },
      ),
    [
      favoritos,
      favoritosDetalhes,
    ],
  );

  const value = useMemo(
    () => ({
      favoritos,
      favoritosDetalhes,
      listaFavoritos,
      totalFavoritos:
        favoritos.length,
      estaFavorito,
      alternarFavorito,
      atualizarDetalhesFavorito,
      removerTodosFavoritos,
    }),
    [
      favoritos,
      favoritosDetalhes,
      listaFavoritos,
      estaFavorito,
      alternarFavorito,
      atualizarDetalhesFavorito,
      removerTodosFavoritos,
    ],
  );

  return (
    <FavoritesContext.Provider value={value}>
      {children}
    </FavoritesContext.Provider>
  );
}

export function useFavorites() {
  const contexto = useContext(
    FavoritesContext,
  );

  if (!contexto) {
    throw new Error(
      "useFavorites deve ser usado dentro do FavoritesProvider.",
    );
  }

  return contexto;
}