import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import { obterDashboard } from "../services/dashboardService";
import websocketService from "../services/websocketService";

const INTERVALO_ATUALIZACAO = 60_000;

const FILTROS_INICIAIS = {
  lucro: 0,
  score: 0,
  mercado: "",
};

function normalizarLista(valor) {
  return Array.isArray(valor)
    ? valor
    : [];
}

function normalizarObjeto(valor) {
  return (
    valor &&
    typeof valor === "object" &&
    !Array.isArray(valor)
  )
    ? valor
    : {};
}

function normalizarNumero(valor) {
  const numero = Number(valor);

  return Number.isFinite(numero)
    ? numero
    : 0;
}

function normalizarTexto(valor) {
  return String(valor ?? "")
    .trim()
    .toLowerCase();
}

function montarAnalytics(dashboardData) {
  const dashboardNormalizado =
    normalizarObjeto(dashboardData);

  const analyticsDashboard =
    normalizarObjeto(
      dashboardNormalizado.analytics,
    );

  const summaryAnalytics =
    normalizarObjeto(
      analyticsDashboard.summary,
    );

  const summaryDireto =
    normalizarObjeto(
      dashboardNormalizado.summary,
    );

  const insightsAnalytics =
    normalizarLista(
      analyticsDashboard.insights,
    );

  const insightsDiretos =
    normalizarLista(
      dashboardNormalizado.insights,
    );

  return {
    ...analyticsDashboard,

    summary: {
      ...summaryDireto,
      ...summaryAnalytics,
    },

    insights:
      insightsAnalytics.length > 0
        ? insightsAnalytics
        : insightsDiretos,

    scanner_status:
      analyticsDashboard.scanner_status ??
      dashboardNormalizado.scanner_status ??
      "Sem dados",
  };
}

function filtrarSurebets(
  surebets,
  filtros,
) {
  const lucroMinimo = normalizarNumero(
    filtros?.lucro,
  );

  const scoreMinimo = normalizarNumero(
    filtros?.score,
  );

  const mercadoFiltro = normalizarTexto(
    filtros?.mercado,
  );

  return surebets.filter((surebet) => {
    const lucro = normalizarNumero(
      surebet?.lucro_percentual,
    );

    const scoreInteligente =
      normalizarNumero(
        surebet
          ?.opportunity_intelligence_score ??
          surebet?.opportunity_score,
      );

    const mercado = normalizarTexto(
      surebet?.mercado,
    );

    const atendeLucro =
      lucro >= lucroMinimo;

    const atendeScore =
      scoreInteligente >= scoreMinimo;

    const atendeMercado =
      !mercadoFiltro ||
      mercado === mercadoFiltro;

    return (
      atendeLucro &&
      atendeScore &&
      atendeMercado
    );
  });
}

function ordenarSurebets(surebets) {
  return [...surebets].sort(
    (a, b) => {
      const intelligenceScoreA =
        normalizarNumero(
          a
            ?.opportunity_intelligence_score,
        );

      const intelligenceScoreB =
        normalizarNumero(
          b
            ?.opportunity_intelligence_score,
        );

      if (
        intelligenceScoreB !==
        intelligenceScoreA
      ) {
        return (
          intelligenceScoreB -
          intelligenceScoreA
        );
      }

      const opportunityScoreA =
        normalizarNumero(
          a?.opportunity_score,
        );

      const opportunityScoreB =
        normalizarNumero(
          b?.opportunity_score,
        );

      if (
        opportunityScoreB !==
        opportunityScoreA
      ) {
        return (
          opportunityScoreB -
          opportunityScoreA
        );
      }

      const lucroA = normalizarNumero(
        a?.lucro_percentual,
      );

      const lucroB = normalizarNumero(
        b?.lucro_percentual,
      );

      return lucroB - lucroA;
    },
  );
}

export default function useDashboard() {
  const [dashboard, setDashboard] =
    useState({});

  const [jogos, setJogos] =
    useState([]);

  const [
    todasSurebets,
    setTodasSurebets,
  ] = useState([]);

  const [analytics, setAnalytics] =
    useState(null);

  const [
    melhorSurebetBackend,
    setMelhorSurebetBackend,
  ] = useState(null);

  const [filtros, setFiltros] =
    useState(FILTROS_INICIAIS);

  const [loading, setLoading] =
    useState(true);

  const [refreshing, setRefreshing] =
    useState(false);

  const [error, setError] =
    useState("");

  const [
    websocketOnline,
    setWebsocketOnline,
  ] = useState(false);

  const [
    ultimoEvento,
    setUltimoEvento,
  ] = useState(null);

  const carregar = useCallback(async () => {
    try {
      setRefreshing(true);
      setError("");

      const dashboardData =
        await obterDashboard();

      const dashboardNormalizado =
        normalizarObjeto(
          dashboardData,
        );

      const jogosNormalizados =
        normalizarLista(
          dashboardNormalizado
            .jogos_lista,
        );

      const surebetsNormalizadas =
        ordenarSurebets(
          normalizarLista(
            dashboardNormalizado
              .surebets,
          ),
        );

      const analyticsNormalizado =
        montarAnalytics(
          dashboardNormalizado,
        );

      setDashboard(
        dashboardNormalizado,
      );

      setJogos(
        jogosNormalizados,
      );

      setTodasSurebets(
        surebetsNormalizadas,
      );

      setAnalytics(
        analyticsNormalizado,
      );

      setMelhorSurebetBackend(
        dashboardNormalizado
          .melhor_surebet ?? null,
      );
    } catch (err) {
      console.error(
        "Erro ao carregar o Dashboard:",
        err,
      );

      setError(
        err instanceof Error
          ? err.message
          : (
            "Erro inesperado ao carregar " +
            "os dados."
          ),
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  const aplicarFiltros = useCallback(
    (novosFiltros) => {
      setFiltros({
        lucro: normalizarNumero(
          novosFiltros?.lucro,
        ),

        score: normalizarNumero(
          novosFiltros?.score,
        ),

        mercado: normalizarTexto(
          novosFiltros?.mercado,
        ),
      });
    },
    [],
  );

  useEffect(() => {
    const carregamentoInicial =
      window.setTimeout(() => {
        void carregar();
      }, 0);

    const intervalo =
      window.setInterval(() => {
        void carregar();
      }, INTERVALO_ATUALIZACAO);

    return () => {
      window.clearTimeout(
        carregamentoInicial,
      );

      window.clearInterval(
        intervalo,
      );
    };
  }, [carregar]);

  useEffect(() => {
    websocketService.connect();

    const verificarConexao =
      window.setInterval(() => {
        setWebsocketOnline(
          websocketService.connected,
        );
      }, 1_000);

    const unsubscribe =
      websocketService.subscribe(
        (evento) => {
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
        },
      );

    return () => {
      window.clearInterval(
        verificarConexao,
      );

      unsubscribe();
    };
  }, [carregar]);

  const surebets = useMemo(() => {
    const filtradas = filtrarSurebets(
      todasSurebets,
      filtros,
    );

    return ordenarSurebets(
      filtradas,
    );
  }, [
    todasSurebets,
    filtros,
  ]);

  const melhorSurebet = useMemo(() => {
    if (surebets.length > 0) {
      return surebets[0];
    }

    const filtrosAtivos =
      filtros.lucro > 0 ||
      filtros.score > 0 ||
      Boolean(filtros.mercado);

    if (filtrosAtivos) {
      return null;
    }

    return melhorSurebetBackend;
  }, [
    surebets,
    filtros,
    melhorSurebetBackend,
  ]);

  const summary = useMemo(
    () =>
      normalizarObjeto(
        analytics?.summary,
      ),
    [analytics],
  );

  const insights = useMemo(
    () =>
      normalizarLista(
        analytics?.insights,
      ),
    [analytics],
  );

  const scannerStatus =
    analytics?.scanner_status ??
    dashboard?.scanner_status ??
    "Sem dados";

  return {
    dashboard,
    jogos,
    surebets,
    todasSurebets,
    analytics,
    summary,
    insights,
    scannerStatus,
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