import { apiGet } from "./api";

export async function listarSurebets() {
  return apiGet("/api/surebets");
}