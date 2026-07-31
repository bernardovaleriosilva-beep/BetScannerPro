import { apiGet } from "./api";

export async function obterDashboard() {
  return apiGet("/api/dashboard");
}