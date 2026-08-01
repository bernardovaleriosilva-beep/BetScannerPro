import { Suspense, lazy } from "react";

import "./App.css";

import AlertCenter from "./components/alerts/AlertCenter";
import ActivityFeed from "./components/dashboard/ActivityFeed";
import BestSurebet from "./components/dashboard/BestSurebet";
import ExecutiveSummary from "./components/dashboard/ExecutiveSummary";
import InsightCards from "./components/dashboard/InsightCards";
import RecentActivity from "./components/dashboard/RecentActivity";
import StatusBar from "./components/dashboard/StatusBar";
import ErrorMessage from "./components/ErrorMessage";
import FilterPanel from "./components/filters/FilterPanel";
import Header from "./components/Header";
import JogosTable from "./components/JogosTable";
import Loading from "./components/Loading";
import Sidebar from "./components/Sidebar";
import StatsCards from "./components/StatsCards";
import SurebetsList from "./components/SurebetsList";
import { useSystemStatus } from "./context/SystemStatusContext";
import useDashboard from "./hooks/useDashboard";
import useRealtimeAlerts from "./hooks/useRealtimeAlerts";
import useRealtimeNotifications from "./hooks/useRealtimeNotifications";
import useRealtimeStatus from "./hooks/useRealtimeStatus";
import ToastContainer from "./ui/ToastContainer";

const MarketChart = lazy(() =>
  import("./components/charts/MarketChart"),
);

const HouseChart = lazy(() =>
  import("./components/charts/HouseChart"),
);

function App() {
  useRealtimeNotifications();
  useRealtimeStatus();
  useRealtimeAlerts();

  const { status } = useSystemStatus();

  const {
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
    atualizar,
  } = useDashboard();

  const mercados = Array.isArray(
    analytics?.mercados,
  )
    ? analytics.mercados
    : [];

  const casas = Array.isArray(
    analytics?.casas,
  )
    ? analytics.casas
    : [];

  const insights = Array.isArray(
    analytics?.insights,
  )
    ? analytics.insights
    : [];

  return (
    <div className="layout">
      <ToastContainer />

      <Sidebar />

      <div className="conteudo">
        <Header
          dashboard={dashboard}
          atualizando={refreshing}
          onAtualizar={atualizar}
        />

        <main>
          <StatusBar
            apiOnline={status.api}
            scannerOnline={status.scanner}
            bancoOnline={status.banco}
            frontendOnline={status.frontend}
            websocketOnline={status.websocket}
          />

          <StatsCards
            dashboard={dashboard}
            jogos={jogos}
            surebets={surebets}
          />

          <FilterPanel
            filtros={filtros}
            onApply={aplicarFiltros}
            refreshing={refreshing}
            totalResultados={surebets.length}
          />

          {loading && (
            <Loading texto="Carregando dados do BetScanner Pro..." />
          )}

          {!loading && error && (
            <ErrorMessage
              erro={error}
              onRetry={atualizar}
            />
          )}

          {!loading && !error && (
            <>
              <InsightCards analytics={analytics} />

              <ExecutiveSummary
                summary={analytics?.summary}
                insights={insights}
              />

              <AlertCenter surebets={surebets} />

              <div className="dashboard-intelligence-grid">
                <BestSurebet surebet={melhorSurebet} />

                <RecentActivity
                  ultimaAtualizacao={
                    dashboard.ultima_atualizacao
                  }
                  quantidadeJogos={
                    dashboard.jogos
                  }
                  quantidadeSurebets={
                    dashboard.surebets_ativas
                  }
                />
              </div>

              <Suspense
                fallback={
                  <div className="analytics-grid">
                    <div className="card">
                      Carregando gráfico...
                    </div>

                    <div className="card">
                      Carregando gráfico...
                    </div>
                  </div>
                }
              >
                <div className="analytics-grid">
                  <MarketChart data={mercados} />

                  <HouseChart data={casas} />
                </div>
              </Suspense>

              <ActivityFeed />

              <div id="surebets-ativas">
                <SurebetsList surebets={surebets} />
              </div>

              <JogosTable jogos={jogos} />
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;