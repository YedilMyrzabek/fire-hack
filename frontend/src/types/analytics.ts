// Response for GET /api/analytics/summary
export type AnalyticsOverview = {
  totalTickets: number;
  processedTickets: number;
  failedTickets: number;
  pendingTickets: number;
  avgProcessingTimeMs: number;
};

export type AnalyticsTypeDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsSentimentDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsLanguageDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsSegmentDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsOfficeDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsCityDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsRegionDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsManagerDistribution = {
  name: string;
  count: number;
  percentage: number;
};

export type AnalyticsSummaryResponse = {
  overview: AnalyticsOverview;
  byType: AnalyticsTypeDistribution[];
  bySentiment: AnalyticsSentimentDistribution[];
  byLanguage: AnalyticsLanguageDistribution[];
  bySegment: AnalyticsSegmentDistribution[];
  byOffice: AnalyticsOfficeDistribution[];
  byCity: AnalyticsCityDistribution[];
  byRegion?: AnalyticsRegionDistribution[];
  byManager: AnalyticsManagerDistribution[];
};

// Represents a dynamic grouped record. E.g., { "office": "Алматы", "type": "Жалоба", "count": 3 }
export type AnalyticsDistributionItem = Record<string, string | number> & { count: number };

export type AnalyticsDistributionResponse = {
  data: AnalyticsDistributionItem[];
};
