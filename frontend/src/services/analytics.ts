import { AnalyticsSummaryResponse, AnalyticsDistributionResponse } from "@/types/api";


/**
 * Fetches the global analytics summary from the backend.
 */
export async function getAnalyticsSummary(): Promise<AnalyticsSummaryResponse> {
  const response = await fetch(`/api/analytics/summary`);
  
  if (!response.ok) {
    throw new Error(`Failed to fetch analytics: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Fetches dynamic distribution (cross-tab) data for building charts based on grouped criteria.
 */
export async function getAnalyticsDistribution(groupBy: string[]): Promise<AnalyticsDistributionResponse> {
  const queryParam = groupBy.join(",");
  const response = await fetch(`/api/analytics/distribution?groupBy=${queryParam}`);
  
  if (!response.ok) {
    throw new Error(`Failed to fetch analytics distribution: ${response.statusText}`);
  }

  return response.json();
}
