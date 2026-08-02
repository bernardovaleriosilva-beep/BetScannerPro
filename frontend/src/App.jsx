import { Suspense, lazy } from "react";

import "./App.css";

import AlertCenter from "./components/alerts/AlertCenter";
import CommandCenter from "./components/command/CommandCenter";
import ActivityFeed from "./components/dashboard/ActivityFeed";
import BestSurebet from "./components/dashboard/BestSurebet";
import ExecutiveSummary from "./components/dashboard/ExecutiveSummary";
import InsightCards from "./components/dashboard/InsightCards";
import RecentActivity from "./components/dashboard/RecentActivity";
import StatusBar from "./components/dashboard/StatusBar";
import ErrorMessage from "./components/ErrorMessage";
import FavoritesPanel from "./components/favorites/FavoritesPanel";
import FilterPanel from "./components/filters/FilterPanel";
import Header from "./components/Header";
import JogosTable from "./components/JogosTable";
import Sidebar from "./components/Sidebar";
import StatsCards from "./components/StatsCards";
import SurebetsList from "./components/SurebetsList";
import { useSystemStatus } from "./context/SystemStatusContext";
import useDashboard from "./hooks/useDashboard";
import useRealtimeAlerts from "./hooks/useRealtimeAlerts";
import useRealtimeNotifications from "./hooks/useRealtimeNotifications";
import useRealtimeStatus from "./hooks/useRealtimeStatus";
import Skeleton from "./ui/Skeleton/Skeleton";
import ToastContainer from "./ui/ToastContainer";

const MarketChart = lazy(() =>
  import("./components/charts/MarketChart"),
);

const HouseChart = lazy(() =>
  import("./components/charts/HouseChart"),
);

function DashboardSkeleton() {
  return (
    <div
      className="dashboard-skeleton"
      aria-label="Carregando dados do dashboard"
      aria-busy="true"
    >
      <Skeleton height="210px" />

      <div className="dashboard-skeleton__stats">
        <Skeleton height="170px" />
        <Skeleton height="170px" />
        <Skeleton height="170px" />
        <Skeleton height="170px" />
      </div>

      <Skeleton height="150px" />

      <div className="dashboard-skeleton__wide-grid">
        <Skeleton height="230px" />
        <Skeleton height="230px" />
      </div>

      <div className="dashboard-skeleton__wide-grid">
        <Skeleton height="330px" />
        <Skeleton height="330px" />
      </div>

      <Skeleton height="280px" />
    </div>
  );
}

function ChartsSkeleton() {
  return (
    <div
      className="analytics-grid"
      aria-label="Carregando gráficos"
      aria-busy="true"
    >
      <Skeleton height="330px" />
      <Skeleton height="330px" />
    </div>
  );
}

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

          {loading && <DashboardSkeleton />}

          {!loading && error && (
            <ErrorMessage
              erro={error}
              onRetry={atualizar}
            />
          )}

          {!loading && !error && (
            <>
              <CommandCenter
                dashboard={dashboard}
                melhorSurebet={melhorSurebet}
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

              <InsightCards analytics={analytics} />

              <ExecutiveSummary
                summary={analytics?.summary}
                insights={insights}
              />

              <AlertCenter surebets={surebets} />

              <FavoritesPanel />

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

              <Suspense fallback={<ChartsSkeleton />}>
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