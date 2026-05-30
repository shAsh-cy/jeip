/**
 * Hook encapsulating the async lifecycle for project-level analytics.
 *
 * Follows SRP: the dashboard component orchestrates layout, this hook
 * owns fetch state. This separation lets us test data-fetching logic
 * independently of rendering.
 */

import { useState, useEffect, useCallback } from "react";
import { JEIPApiClient, AnalyticsResult, ApiError } from "../api/client";

export interface UseProjectAnalyticsOptions {
  projectKey: string;
  apiClient: JEIPApiClient;
}

export interface UseProjectAnalyticsReturn {
  /** Resolved analytics payload, null until first successful fetch */
  data: AnalyticsResult | null;
  /** True while the initial or subsequent fetch is in-flight */
  isLoading: boolean;
  /** Human-readable error message on failure, null on success */
  error: string | null;
  /** Imperative refetch trigger for retry buttons or interval polls */
  refetch: () => void;
}

export function useProjectAnalytics({
  projectKey,
  apiClient,
}: UseProjectAnalyticsOptions): UseProjectAnalyticsReturn {
  const [data, setData] = useState<AnalyticsResult | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Memoised fetch to avoid re-creating the closure on every render cycle.
  // Callers can invoke refetch() for manual retry without triggering
  // unnecessary effect re-runs.
  const fetchAnalytics = useCallback(async () => {
    if (!projectKey) return;

    setIsLoading(true);
    setError(null);

    try {
      const result = await apiClient.getProjectAnalytics(projectKey);
      setData(result);
    } catch (err) {
      const message =
        err instanceof ApiError
          ? `${err.message} (${err.status})`
          : err instanceof Error
            ? err.message
            : "An unexpected error occurred";
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, [projectKey, apiClient]);

  // Trigger fetch on mount and when projectKey changes.
  // No polling interval — analytics data changes infrequently and
  // the user can manually refetch via the retry affordance.
  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  return { data, isLoading, error, refetch: fetchAnalytics };
}
