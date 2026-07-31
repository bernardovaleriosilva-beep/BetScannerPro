import { useCallback, useEffect, useState } from "react";

import {
  buscarDashboard,
  buscarJogos,
  buscarSurebets,
} from "../api/api";

const INTERVALO = 60000;

export function useDashboard() {
  const [dashboard, setDashboard] = useState({});
  const [jogos, setJogos] = useState([]);
  const [surebets, setSurebets] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [erro, setErro] = useState("");

  const atualizar = useCallback(async () => {
    try {
      setErro("");
      setRefreshing(true);

      const [
        dadosDashboard,
        dadosJogos,
        dadosSurebets,
      ] = await Promise.all([
        buscarDashboard(),
        buscarJogos(),
        buscarSurebets(),
      ]);

      setDashboard(dadosDashboard);
      setJogos(dadosJogos);
      setSurebets(dadosSurebets);
    } catch (e) {
      setErro(e.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    atualizar();

    const timer = setInterval(
      atualizar,
      INTERVALO,
    );

    return () => clearInterval(timer);
  }, [atualizar]);

  return {
    dashboard,
    jogos,
    surebets,
    loading,
    refreshing,
    erro,
    atualizar,
  };
}