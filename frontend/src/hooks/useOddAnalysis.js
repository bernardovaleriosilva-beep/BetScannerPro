import {
  useCallback,
  useEffect,
  useState,
} from "react";

import {
  obterAnaliseOdd,
} from "../services/oddAnalysisService";

function normalizarObjeto(valor) {
  return (
    valor &&
    typeof valor === "object" &&
    !Array.isArray(valor)
  )
    ? valor
    : null;
}

function normalizarLista(valor) {
  return Array.isArray(valor)
    ? valor
    : [];
}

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
        await obterAnaliseOdd(
          oddId,
        );

      setAnalise(
        normalizarObjeto(
          dados,
        ),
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
          : (
            "Erro ao carregar a análise " +
            "da odd."
          ),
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

  const odd = normalizarObjeto(
    analise?.odd,
  );

  const historico =
    normalizarLista(
      analise?.historico,
    );

  const estatisticas =
    normalizarObjeto(
      analise?.estatisticas,
    );

  const previsao =
    normalizarObjeto(
      analise?.previsao,
    );

  const trend =
    normalizarObjeto(
      analise?.trend,
    );

  const trendIntelligence =
    normalizarObjeto(
      analise?.trend_intelligence,
    );

  return {
    analise,

    odd,
    historico,
    estatisticas,
    previsao,
    trend,
    trendIntelligence,

    loading,
    error,

    atualizar: carregar,
  };
}