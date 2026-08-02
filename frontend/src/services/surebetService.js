const API_URL = "http://127.0.0.1:8001";

export async function listarSurebets({
  lucroMinimo = 0,
  scoreMinimo = 0,
  mercado = "",
} = {}) {
  const parametros = new URLSearchParams();

  if (Number(lucroMinimo) > 0) {
    parametros.set(
      "lucro_minimo",
      String(lucroMinimo),
    );
  }

  if (Number(scoreMinimo) > 0) {
    parametros.set(
      "score_minimo",
      String(scoreMinimo),
    );
  }

  if (mercado?.trim()) {
    parametros.set(
      "mercado",
      mercado.trim(),
    );
  }

  const query = parametros.toString();

  const url = query
    ? `${API_URL}/api/surebets?${query}`
    : `${API_URL}/api/surebets`;

  const resposta = await fetch(url);

  if (!resposta.ok) {
    throw new Error(
      "Não foi possível carregar as surebets.",
    );
  }

  const dados = await resposta.json();

  return Array.isArray(dados) ? dados : [];
}