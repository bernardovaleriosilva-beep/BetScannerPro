const API_BASE_URL = "http://127.0.0.1:8001";

export async function apiGet(endpoint) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: {
      Accept: "application/json",
    },
  });

  if (!response.ok) {
    throw new Error(
      `Erro ${response.status}: ${response.statusText}`,
    );
  }

  return response.json();
}