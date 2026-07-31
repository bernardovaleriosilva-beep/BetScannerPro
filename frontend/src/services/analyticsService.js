import { apiGet } from "./api";

export async function obterAnalytics() {
  return apiGet("/api/analytics");
}