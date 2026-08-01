import {
  useCallback,
  useEffect,
  useState,
} from "react";

import {
  obterHistoricoOdd,
} from "../services/oddHistoryService";

export default function useOddHistory(oddId) {
  const [historico, setHistorico] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const carregarHistorico = useCallback(async () => {
    if (!oddId) {
      setHistorico([]);
      setError("");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const dados = await obterHistoricoOdd(oddId);

      setHistorico(dados);
    } catch (err) {
      setHistorico([]);

      setError(
        err instanceof Error
          ? err.message
          : "Erro inesperado ao carregar o histórico.",
      );
    } finally {
      setLoading(false);
    }
  }, [oddId]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void carregarHistorico();
    }, 0);

    return () => {
      window.clearTimeout(timer);
    };
  }, [carregarHistorico]);

  return {
    historico,
    loading,
    error,
    atualizar: carregarHistorico,
  };
}