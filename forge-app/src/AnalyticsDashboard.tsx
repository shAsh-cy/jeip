/**
 * AnalyticsDashboard — Forge jira:projectPage module.
 *
 * Orchestrates four independent dashboard sections using data from
 * useProjectAnalytics. Each section self-manages its own loading
 * skeleton so partial data renders immediately as the API responds.
 *
 * Architecture:
 * - Data: useProjectAnalytics hook (SRP — fetching isolated from rendering)
 * - Metrics: @jeip/ui MetricTile (reuse, not reinvent)
 * - Trend: @jeip/ui TrendChart (dependency-free SVG)
 * - Distribution: ScoreDistributionBar (custom inline SVG, focused component)
 * - Failures: @jeip/ui FailureList (ranked horizontal bars)
 */

import React from "react";
import ReactDOM from "react-dom";
import {
  ErrorBoundary,
  MetricTile,
  TrendChart,
  FailureList,
  LoadingSkeleton,
  injectStyles,
  spacing,
  fontFamily,
  fontSize,
  fontWeight,
  textColors,
  borderColors,
  surfaceColors,
  brandColors,
} from "@jeip/ui";
import { JEIPApiClient, IssueType } from "./api/client";
import { useProjectAnalytics } from "./hooks/useProjectAnalytics";
import { ScoreDistributionBar } from "./components/ScoreDistributionBar";

// Instruct TS compiler about dynamic CommonJS require inside standard web iframe contexts
declare const require: any;

const BACKEND_URL = "http://localhost:8000";
const apiClient = new JEIPApiClient(BACKEND_URL);

// --- Section heading style factory (DRY across all dashboard sections) ---

const sectionHeadingStyle: React.CSSProperties = {
  margin: 0,
  fontSize: fontSize.sm,
  fontWeight: fontWeight.bold,
  color: textColors.subtle,
  textTransform: "uppercase",
  letterSpacing: "0.8px",
  textAlign: "left",
};

// --- Helper: compute "most improved week" from weekly trend data ---

function computeMostImprovedWeek(
  trend: { week_start: string; average_score: number }[]
): string {
  if (trend.length < 2) return "–";

  let maxDelta = -Infinity;
  let bestWeek = "";

  for (let i = 1; i < trend.length; i++) {
    const delta = trend[i].average_score - trend[i - 1].average_score;
    if (delta > maxDelta) {
      maxDelta = delta;
      bestWeek = trend[i].week_start;
    }
  }

  if (maxDelta <= 0) return "None";

  // Format ISO date to short label
  try {
    const d = new Date(bestWeek);
    if (isNaN(d.getTime())) return bestWeek;
    return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
  } catch {
    return bestWeek;
  }
}

// --- Helper: compute duplicate rate approximation from score distribution ---
// The backend AnalyticsResult does not include a dedicated duplicate_rate field.
// We derive the "poor quality ratio" as a proxy: (0–20 + 21–40) / total.

function computeLowQualityRate(dist: {
  range_0_20: number;
  range_21_40: number;
  range_41_60: number;
  range_61_80: number;
  range_81_100: number;
}): string {
  const total =
    dist.range_0_20 + dist.range_21_40 + dist.range_41_60 + dist.range_61_80 + dist.range_81_100;
  if (total === 0) return "–";
  const lowCount = dist.range_0_20 + dist.range_21_40;
  return `${Math.round((lowCount / total) * 100)}%`;
}

/**
 * Empty state illustration — inline SVG so zero external dependencies.
 * Renders a minimal chart/document icon with a "No data yet" message.
 */
const EmptyStateIllustration: React.FC = () => (
  <div
    style={{
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      padding: spacing.xxl,
      gap: spacing.md,
    }}
  >
    <svg
      width="120"
      height="100"
      viewBox="0 0 120 100"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      {/* Document shape */}
      <rect x="20" y="10" width="80" height="80" rx="6" fill="#F4F5F7" stroke="#DFE1E6" strokeWidth="2" />
      {/* Chart bars inside document */}
      <rect x="35" y="55" width="12" height="25" rx="2" fill="#DFE1E6" />
      <rect x="54" y="42" width="12" height="38" rx="2" fill="#DFE1E6" />
      <rect x="73" y="30" width="12" height="50" rx="2" fill="#DFE1E6" />
      {/* Trend line */}
      <path d="M35 50 L54 38 L73 28" stroke="#97A0AF" strokeWidth="2" strokeLinecap="round" fill="none" />
      {/* Small circles at trend points */}
      <circle cx="35" cy="50" r="3" fill="#97A0AF" />
      <circle cx="54" cy="38" r="3" fill="#97A0AF" />
      <circle cx="73" cy="28" r="3" fill="#97A0AF" />
    </svg>
    <div
      style={{
        fontSize: fontSize.lg,
        fontWeight: fontWeight.semibold,
        color: textColors.default,
        textAlign: "center",
      }}
    >
      No analytics data yet
    </div>
    <div
      style={{
        fontSize: fontSize.sm,
        color: textColors.subtle,
        textAlign: "center",
        maxWidth: "280px",
        lineHeight: "1.5",
      }}
    >
      Start scoring tickets on the issue panel to see quality trends,
      score distributions, and common failure patterns for this project.
    </div>
  </div>
);

/**
 * Error state with retry affordance.
 */
const ErrorState: React.FC<{ message: string; onRetry: () => void }> = ({
  message,
  onRetry,
}) => (
  <div
    style={{
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      padding: spacing.xl,
      gap: spacing.sm,
      border: `1px solid ${borderColors.default}`,
      borderRadius: "8px",
      backgroundColor: surfaceColors.sunken,
    }}
  >
    <div
      style={{
        fontSize: fontSize.md,
        fontWeight: fontWeight.semibold,
        color: textColors.danger,
      }}
    >
      Failed to load analytics
    </div>
    <div
      style={{
        fontSize: fontSize.sm,
        color: textColors.subtle,
        textAlign: "center",
        maxWidth: "360px",
      }}
    >
      {message}
    </div>
    <button
      onClick={onRetry}
      style={{
        marginTop: spacing.xs,
        padding: "8px 20px",
        fontSize: fontSize.sm,
        fontWeight: fontWeight.semibold,
        color: "#FFFFFF",
        backgroundColor: brandColors.primary,
        border: "none",
        borderRadius: "4px",
        cursor: "pointer",
        transition: "background-color 0.15s ease",
      }}
      onMouseEnter={(e) => {
        (e.currentTarget.style.backgroundColor = brandColors.primaryHovered);
      }}
      onMouseLeave={(e) => {
        (e.currentTarget.style.backgroundColor = brandColors.primary);
      }}
    >
      Retry
    </button>
  </div>
);

/**
 * Main analytics dashboard component.
 *
 * Layout:
 *  1. Header row: project key + total tickets badge
 *  2. Summary MetricTiles (4-column grid)
 *  3. Weekly trend line chart (TrendChart)
 *  4. Score distribution stacked bar (ScoreDistributionBar)
 *  5. Common failures ranked list (FailureList)
 */
export const AnalyticsDashboard: React.FC = () => {
  injectStyles();

  // --- Resolve project context from Forge SDK ---
  let projectKey = "PROJ";

  try {
    const reactSdk = require("@forge/react");
    if (reactSdk && typeof reactSdk.useProductContext === "function") {
      const context = reactSdk.useProductContext();
      if (context?.extension?.project?.key) {
        projectKey = context.extension.project.key;
      }
    }
  } catch {
    // Testing or non-Forge environment — use default mock key
  }

  const { data, isLoading, error, refetch } = useProjectAnalytics({
    projectKey,
    apiClient,
  });

  // --- Full-page error state ---
  if (error && !data) {
    return <ErrorState message={error} onRetry={refetch} />;
  }

  // --- Full-page empty state (API returned but no tickets evaluated) ---
  if (!isLoading && data && data.total_tickets_evaluated === 0) {
    return <EmptyStateIllustration />;
  }

  return (
    <div
      style={{
        fontFamily: fontFamily.sans,
        color: textColors.default,
        display: "flex",
        flexDirection: "column",
        gap: spacing.lg,
        padding: spacing.lg,
        maxWidth: "960px",
        margin: "0 auto",
      }}
    >
      {/* 1. Header Row */}
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <div>
          <h1
            style={{
              margin: 0,
              fontSize: fontSize.xl,
              fontWeight: fontWeight.bold,
              color: textColors.default,
            }}
          >
            Engineering Intelligence
          </h1>
          <span
            style={{
              fontSize: fontSize.sm,
              color: textColors.subtle,
            }}
          >
            Project: {projectKey}
          </span>
        </div>

        {/* Total tickets badge */}
        {isLoading ? (
          <LoadingSkeleton width={80} height={28} />
        ) : (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "6px",
              backgroundColor: surfaceColors.sunken,
              border: `1px solid ${borderColors.default}`,
              borderRadius: "16px",
              padding: "4px 14px",
              fontSize: fontSize.sm,
              fontWeight: fontWeight.semibold,
              color: textColors.default,
            }}
          >
            <span style={{ color: brandColors.primary, fontWeight: fontWeight.bold }}>
              {data?.total_tickets_evaluated ?? 0}
            </span>
            tickets evaluated
          </div>
        )}
      </header>

      {/* 2. Summary Metrics Grid */}
      <section aria-label="Summary Metrics">
        <h2 style={sectionHeadingStyle}>Overview</h2>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(4, 1fr)",
            gap: spacing.sm,
            marginTop: spacing.sm,
          }}
        >
          <MetricTile
            label="Avg Score"
            value={data ? Math.round(data.average_score) : "–"}
            isLoading={isLoading}
          />
          <MetricTile
            label="Total Tickets"
            value={data ? data.total_tickets_evaluated : "–"}
            isLoading={isLoading}
          />
          <MetricTile
            label="Low Quality"
            value={data ? computeLowQualityRate(data.score_distribution) : "–"}
            isLoading={isLoading}
          />
          <MetricTile
            label="Best Week"
            value={data ? computeMostImprovedWeek(data.weekly_trend) : "–"}
            isLoading={isLoading}
          />
        </div>
      </section>

      {/* 3. Weekly Trend Chart */}
      <section aria-label="Weekly Score Trend">
        <h2 style={sectionHeadingStyle}>Score Trend</h2>
        <div style={{ marginTop: spacing.sm }}>
          {isLoading ? (
            <LoadingSkeleton height={160} />
          ) : (
            <TrendChart
              points={data?.weekly_trend ?? []}
              height={180}
              style={{
                border: `1px solid ${borderColors.default}`,
                borderRadius: "6px",
                padding: spacing.sm,
                backgroundColor: surfaceColors.raised,
              }}
            />
          )}
        </div>
      </section>

      {/* 4. Score Distribution Bar */}
      <section aria-label="Score Distribution">
        <h2 style={sectionHeadingStyle}>Score Distribution</h2>
        <div
          style={{
            marginTop: spacing.sm,
            padding: spacing.md,
            border: `1px solid ${borderColors.default}`,
            borderRadius: "6px",
            backgroundColor: surfaceColors.raised,
          }}
        >
          {isLoading ? (
            <LoadingSkeleton height={28} />
          ) : data ? (
            <ScoreDistributionBar distribution={data.score_distribution} />
          ) : null}
        </div>
      </section>

      {/* 5. Common Failures */}
      <section aria-label="Common Failures">
        <h2 style={sectionHeadingStyle}>Common Failures</h2>
        <div style={{ marginTop: spacing.sm }}>
          {isLoading ? (
            <div style={{ display: "flex", flexDirection: "column", gap: spacing.xs }}>
              <LoadingSkeleton height={40} />
              <LoadingSkeleton height={40} />
              <LoadingSkeleton height={40} />
            </div>
          ) : (
            <FailureList
              failures={data?.common_failures ?? []}
              style={{
                padding: spacing.md,
                border: `1px solid ${borderColors.default}`,
                borderRadius: "6px",
                backgroundColor: surfaceColors.raised,
              }}
            />
          )}
        </div>
      </section>
    </div>
  );
};

// --- Application Mount ---

export function AnalyticsDashboardApp(): React.ReactElement {
  return (
    <ErrorBoundary>
      <AnalyticsDashboard />
    </ErrorBoundary>
  );
}

const rootElement = document.getElementById("root");
if (rootElement) {
  ReactDOM.render(
    <React.StrictMode>
      <AnalyticsDashboardApp />
    </React.StrictMode>,
    rootElement
  );
}
