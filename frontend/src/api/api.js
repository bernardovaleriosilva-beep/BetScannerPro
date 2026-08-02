const API_URL = "http://127.0.0.1:8001";

async function requisicao(endpoint) {
  const resposta = await fetch(`${API_URL}${endpoint}`);

  if (!resposta.ok) {
    throw new Error(
      `Erro ${resposta.status}: ${resposta.statusText}`,
    );
  }

  return resposta.json();
}

export function buscarDashboard() {
  return requisicao("/api/dashboard");
}

export function buscarJogos() {
  return requisicao("/api/jogos");
}

export function buscarSurebets() {
  return requisicao("/api/surebets");
}