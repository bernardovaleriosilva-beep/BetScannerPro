import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import { obterAnalytics } from "../services/analyticsService";
import { obterDashboard } from "../services/dashboardService";
import { listarJogos } from "../services/jogoService";
import { listarSurebets } from "../services/surebetService";
import websocketService from "../services/websocketService";

const INTERVALO_ATUALIZACAO = 60_000;

const FILTROS_INICIAIS = {
  lucro: 0,
  score: 0,
  mercado: "",
};

export default function useDashboard() {
  const [dashboard, setDashboard] = useState({});
  const [jogos, setJogos] = useState([]);
  const [surebets, setSurebets] = useState([]);
  const [analytics, setAnalytics] = useState(null);

  const [filtros, setFiltros] = useState(
    FILTROS_INICIAIS,
  );

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const [websocketOnline, setWebsocketOnline] =
    useState(false);

  const [ultimoEvento, setUltimoEvento] =
    useState(null);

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
        listarSurebets({
          lucroMinimo: filtros.lucro,
          scoreMinimo: filtros.score,
          mercado: filtros.mercado,
        }),
        obterAnalytics(),
      ]);

      setDashboard(dashboardData ?? {});

      setJogos(
        Array.isArray(jogosData)
          ? jogosData
          : [],
      );

      setSurebets(
        Array.isArray(surebetsData)
          ? surebetsData
          : [],
      );

      setAnalytics(analyticsData ?? null);
    } catch (err) {
      console.error(
        "Erro ao carregar o Dashboard:",
        err,
      );

      setError(
        err instanceof Error
          ? err.message
          : "Erro inesperado ao carregar os dados.",
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [filtros]);

  const aplicarFiltros = useCallback(
    (novosFiltros) => {
      setFiltros({
        lucro: Number(
          novosFiltros?.lucro ?? 0,
        ),
        score: Number(
          novosFiltros?.score ?? 0,
        ),
        mercado:
          novosFiltros?.mercado?.trim() ?? "",
      });
    },
    [],
  );

  useEffect(() => {
    const carregamentoInicial = window.setTimeout(
      () => {
        void carregar();
      },
      0,
    );

    const intervalo = window.setInterval(
      () => {
        void carregar();
      },
      INTERVALO_ATUALIZACAO,
    );

    return () => {
      window.clearTimeout(carregamentoInicial);
      window.clearInterval(intervalo);
    };
  }, [carregar]);

  useEffect(() => {
    websocketService.connect();

    const verificarConexao = window.setInterval(
      () => {
        setWebsocketOnline(
          websocketService.connected,
        );
      },
      1_000,
    );

    const unsubscribe =
      websocketService.subscribe((evento) => {
        console.log(
          "Evento WebSocket recebido:",
          evento,
        );

        setUltimoEvento(evento);

        if (
          evento.tipo === "conexao" &&
          evento.status === "conectado"
        ) {
          setWebsocketOnline(true);
          return;
        }

        const eventosQueAtualizamDashboard = [
          "nova_surebet",
          "surebet_atualizada",
          "surebet_desativada",
          "odds_atualizadas",
          "scanner_concluido",
        ];

        if (
          eventosQueAtualizamDashboard.includes(
            evento.tipo,
          )
        ) {
          void carregar();
        }
      });

    return () => {
      window.clearInterval(verificarConexao);
      unsubscribe();
    };
  }, [carregar]);

  const melhorSurebet = useMemo(() => {
    if (!surebets.length) {
      return null;
    }

    return [...surebets].sort(
      (a, b) =>
        Number(b.lucro_percentual ?? 0) -
        Number(a.lucro_percentual ?? 0),
    )[0];
  }, [surebets]);

  return {
    dashboard,
    jogos,
    surebets,
    analytics,
    melhorSurebet,

    filtros,
    aplicarFiltros,

    loading,
    refreshing,
    error,

    websocketOnline,
    ultimoEvento,

    atualizar: carregar,
  };
}