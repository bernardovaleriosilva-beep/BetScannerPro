const API_URL = "http://127.0.0.1:8001";

export async function obterHistoricoOdd(oddId) {
  const id = Number(oddId);

  if (!Number.isInteger(id) || id <= 0) {
    throw new Error("ID da odd inválido.");
  }

  const resposta = await fetch(
    `${API_URL}/api/odds/${id}/historico`,
  );

  if (!resposta.ok) {
    if (resposta.status === 404) {
      throw new Error("Histórico da odd não encontrado.");
    }

    throw new Error(
      "Não foi possível carregar o histórico da odd.",
    );
  }

  const dados = await resposta.json();

  return Array.isArray(dados) ? dados : [];
}