import { useCallback, useEffect, useMemo, useState } from "react";
import "./App.css";

import BestSurebet from "./components/dashboard/BestSurebet";
import RecentActivity from "./components/dashboard/RecentActivity";
import StatusBar from "./components/dashboard/StatusBar";
import ErrorMessage from "./components/ErrorMessage";
import Header from "./components/Header";
import JogosTable from "./components/JogosTable";
import Loading from "./components/Loading";
import Sidebar from "./components/Sidebar";
import StatsCards from "./components/StatsCards";
import SurebetsList from "./components/SurebetsList";

import { obterDashboard } from "./services/dashboardService";
import { listarJogos } from "./services/jogoService";
import { listarSurebets } from "./services/surebetService";

const INTERVALO_ATUALIZACAO = 60_000;

function App() {
  const [dashboard, setDashboard] = useState({
    jogos: 0,
    odds: 0,
    surebets_ativas: 0,
    fontes_aprovadas: 0,
    ultima_atualizacao: null,
  });

  const [jogos, setJogos] = useState([]);
  const [surebets, setSurebets] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [erro, setErro] = useState("");

  const carregarDados = useCallback(async () => {
    try {
      setErro("");
      setAtualizando(true);

      const [
        dadosDashboard,
        dadosJogos,
        dadosSurebets,
      ] = await Promise.all([
        obterDashboard(),
        listarJogos(),
        listarSurebets(),
      ]);

      setDashboard(dadosDashboard ?? {});

      setJogos(
        Array.isArray(dadosJogos) ? dadosJogos : [],
      );

      setSurebets(
        Array.isArray(dadosSurebets)
          ? dadosSurebets
          : [],
      );
    } catch (error) {
      console.error("Erro ao carregar dashboard:", error);

      setErro(
        error instanceof Error
          ? error.message
          : "Ocorreu um erro inesperado.",
      );
    } finally {
      setCarregando(false);
      setAtualizando(false);
    }
  }, []);

  useEffect(() => {
    carregarDados();

    const intervalo = window.setInterval(
      carregarDados,
      INTERVALO_ATUALIZACAO,
    );

    return () => {
      window.clearInterval(intervalo);
    };
  }, [carregarDados]);

  const melhorSurebet = useMemo(() => {
    if (surebets.length === 0) {
      return null;
    }

    return [...surebets].sort(
      (a, b) =>
        Number(b.lucro_percentual ?? 0) -
        Number(a.lucro_percentual ?? 0),
    )[0];
  }, [surebets]);

  const sistemaOnline = !erro && !carregando;

  return (
    <div className="layout">
      <Sidebar />

      <div className="conteudo">
        <Header
          dashboard={dashboard}
          atualizando={atualizando}
          onAtualizar={carregarDados}
        />

        <main>
          <StatusBar
            apiOnline={sistemaOnline}
            scannerOnline={sistemaOnline}
            bancoOnline={sistemaOnline}
          />

          <StatsCards
            dashboard={dashboard}
            jogos={jogos}
            surebets={surebets}
          />

          {carregando && (
            <Loading texto="Carregando dados do BetScanner Pro..." />
          )}

          {!carregando && erro && (
            <ErrorMessage
              erro={erro}
              onRetry={carregarDados}
            />
          )}

          {!carregando && !erro && (
            <>
              <div className="dashboard-intelligence-grid">
                <BestSurebet surebet={melhorSurebet} />

                <RecentActivity
                  ultimaAtualizacao={
                    dashboard.ultima_atualizacao
                  }
                  quantidadeJogos={dashboard.jogos}
                  quantidadeSurebets={
                    dashboard.surebets_ativas
                  }
                />
              </div>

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