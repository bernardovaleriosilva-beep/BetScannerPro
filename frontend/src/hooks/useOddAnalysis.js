import {
  useCallback,
  useEffect,
  useState,
} from "react";

import { obterAnaliseOdd } from "../services/oddAnalysisService";

export default function useOddAnalysis(
  oddId,
) {
  const [analise, setAnalise] =
    useState(null);

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState("");

  const carregar = useCallback(async () => {
    if (!oddId) {
      setAnalise(null);
      setError("");
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError("");

      const dados =
        await obterAnaliseOdd(oddId);

      setAnalise(
        dados &&
          typeof dados === "object"
          ? dados
          : null,
      );
    } catch (err) {
      console.error(
        "Erro ao carregar análise da odd:",
        err,
      );

      setAnalise(null);

      setError(
        err instanceof Error
          ? err.message
          : "Erro ao carregar a análise da odd.",
      );
    } finally {
      setLoading(false);
    }
  }, [oddId]);

  useEffect(() => {
    const carregamento =
      window.setTimeout(() => {
        void carregar();
      }, 0);

    return () => {
      window.clearTimeout(
        carregamento,
      );
    };
  }, [carregar]);

  return {
    analise,
    odd: analise?.odd ?? null,
    historico: Array.isArray(
      analise?.historico,
    )
      ? analise.historico
      : [],
    estatisticas:
      analise?.estatisticas &&
      typeof analise.estatisticas ===
        "object"
        ? analise.estatisticas
        : null,

    loading,
    error,

    atualizar: carregar,
  };
}