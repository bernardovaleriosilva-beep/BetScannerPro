import "./App.css";

import HouseChart from "./components/charts/HouseChart";
import MarketChart from "./components/charts/MarketChart";
import ActivityFeed from "./components/dashboard/ActivityFeed";
import BestSurebet from "./components/dashboard/BestSurebet";
import InsightCards from "./components/dashboard/InsightCards";
import RecentActivity from "./components/dashboard/RecentActivity";
import StatusBar from "./components/dashboard/StatusBar";
import ErrorMessage from "./components/ErrorMessage";
import Header from "./components/Header";
import JogosTable from "./components/JogosTable";
import Loading from "./components/Loading";
import Sidebar from "./components/Sidebar";
import StatsCards from "./components/StatsCards";
import SurebetsList from "./components/SurebetsList";
import useDashboard from "./hooks/useDashboard";
import useRealtimeNotifications from "./hooks/useRealtimeNotifications";
import ToastContainer from "./ui/ToastContainer";

function App() {
  useRealtimeNotifications();

  const {
    dashboard,
    jogos,
    surebets,
    analytics,
    melhorSurebet,
    loading,
    refreshing,
    error,
    atualizar,
  } = useDashboard();

  const sistemaOnline = !loading && !error;

  const mercados = Array.isArray(
    analytics?.mercados,
  )
    ? analytics.mercados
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
            apiOnline={sistemaOnline}
            scannerOnline={sistemaOnline}
            bancoOnline={sistemaOnline}
            frontendOnline
          />

          <StatsCards
            dashboard={dashboard}
            jogos={jogos}
            surebets={surebets}
          />

          <InsightCards analytics={analytics} />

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
              <div className="dashboard-intelligence-grid">
                <BestSurebet
                  surebet={melhorSurebet}
                />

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

              <div className="analytics-grid">
                <MarketChart data={mercados} />

                <HouseChart
                  data={analytics?.casas ?? []}
                />
              </div>

              <ActivityFeed />

              <div id="surebets-ativas">
                <SurebetsList
                  surebets={surebets}
                />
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