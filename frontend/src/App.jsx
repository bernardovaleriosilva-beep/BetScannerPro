import { useCallback, useEffect, useState } from "react";
import "./App.css";

import ErrorMessage from "./components/ErrorMessage";
import Header from "./components/Header";
import JogosTable from "./components/JogosTable";
import Loading from "./components/Loading";
import Sidebar from "./components/Sidebar";
import StatsCards from "./components/StatsCards";
import SurebetsList from "./components/SurebetsList";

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

  const carregarJson = async (url) => {
    const resposta = await fetch(url, {
      method: "GET",
      headers: {
        Accept: "application/json",
      },
    });

    if (!resposta.ok) {
      throw new Error(
        `Erro ${resposta.status} ao acessar ${url}.`,
      );
    }

    return resposta.json();
  };

  const carregarDados = useCallback(async () => {
    try {
      setErro("");
      setAtualizando(true);

      const [
        dadosDashboard,
        dadosJogos,
        dadosSurebets,
      ] = await Promise.all([
        carregarJson("/api/dashboard"),
        carregarJson("/api/jogos"),
        carregarJson("/api/surebets"),
      ]);

      setDashboard({
        jogos: dadosDashboard?.jogos ?? 0,
        odds: dadosDashboard?.odds ?? 0,
        surebets_ativas:
          dadosDashboard?.surebets_ativas ?? 0,
        fontes_aprovadas:
          dadosDashboard?.fontes_aprovadas ?? 0,
        ultima_atualizacao:
          dadosDashboard?.ultima_atualizacao ?? null,
      });

      setJogos(
        Array.isArray(dadosJogos)
          ? dadosJogos
          : [],
      );

      setSurebets(
        Array.isArray(dadosSurebets)
          ? dadosSurebets
          : [],
      );
    } catch (error) {
      console.error(
        "Erro ao carregar dados da API:",
        error,
      );

      setErro(
        error instanceof Error
          ? error.message
          : "Ocorreu um erro inesperado ao carregar os dados.",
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
              <SurebetsList surebets={surebets} />

              <JogosTable jogos={jogos} />
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;