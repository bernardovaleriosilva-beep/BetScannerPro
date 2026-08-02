import { apiGet } from "./api";

export async function obterAnaliseOdd(oddId) {
  if (!oddId) {
    return null;
  }

  return apiGet(
    `/api/odds/${oddId}/historico/analise`,
  );
}