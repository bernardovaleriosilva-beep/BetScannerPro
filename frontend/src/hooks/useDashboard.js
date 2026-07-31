import { useCallback, useEffect, useMemo, useState } from "react";

import { obterDashboard } from "../services/dashboardService";
import { listarJogos } from "../services/jogoService";
import { listarSurebets } from "../services/surebetService";
import { obterAnalytics } from "../services/analyticsService";

const INTERVALO_ATUALIZACAO = 60000;

export default function useDashboard() {
  const [dashboard, setDashboard] = useState({});
  const [jogos, setJogos] = useState([]);
  const [surebets, setSurebets] = useState([]);
  const [analytics, setAnalytics] = useState(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const carregar = useCallback(async () => {
    try {
      setRefreshing(true);
      setError("");

      const [
        dashboardData,
        jogosData,
        surebetsData,
        analyticsData,
      ] = await Promise.all([
        obterDashboard(),
        listarJogos(),
        listarSurebets(),
        obterAnalytics(),
      ]);

      setDashboard(dashboardData);
      setJogos(jogosData);
      setSurebets(surebetsData);
      setAnalytics(analyticsData);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Erro inesperado.",
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    carregar();

    const intervalo = setInterval(
      carregar,
      INTERVALO_ATUALIZACAO,
    );

    return () => clearInterval(intervalo);
  }, [carregar]);

  const melhorSurebet = useMemo(() => {
    if (!surebets.length) {
      return null;
    }

    return [...surebets].sort(
      (a, b) =>
        (b.lucro_percentual ?? 0) -
        (a.lucro_percentual ?? 0),
    )[0];
  }, [surebets]);

  return {
    dashboard,
    jogos,
    surebets,
    analytics,
    melhorSurebet,
    loading,
    refreshing,
    error,
    atualizar: carregar,
  };
}