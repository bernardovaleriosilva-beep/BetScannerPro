import { apiGet } from "./api";

export async function listarJogos() {
  return apiGet("/api/jogos");
}