import { useQuery } from "@tanstack/react-query";
import { getAnalyticsSummary, getAnalyticsDistribution } from "@/services/analytics";

export const ANALYTICS_QUERY_KEY = ["analyticsSummary"];

export function useAnalyticsSummary(enabled: boolean = true) {
  return useQuery({
    queryKey: ANALYTICS_QUERY_KEY,
    queryFn: getAnalyticsSummary,
    // Analytics can be cached for a minute or refetched on window focus
    staleTime: 60 * 1000,
    enabled,
  });
}

export const ANALYTICS_DISTRIBUTION_QUERY_KEY = ["analyticsDistribution"];

export function useAnalyticsDistribution(groupBy: string[], enabled: boolean = true) {
  return useQuery({
    queryKey: [...ANALYTICS_DISTRIBUTION_QUERY_KEY, ...groupBy],
    queryFn: () => getAnalyticsDistribution(groupBy),
    staleTime: 60 * 1000,
    enabled: enabled && groupBy.length > 0,
  });
}
