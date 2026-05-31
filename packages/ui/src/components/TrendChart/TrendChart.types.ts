import React from "react";

export interface WeeklyTrendPoint {
  /** The starting ISO date string of the week (e.g. "2026-05-24") */
  week_start: string;
  /** The average quality score calculated for all tickets in this week */
  average_score: number;
  /** Total number of tickets scored during this week */
  ticket_count: number;
}

export interface TrendChartProps {
  /** Time-series quality score history points */
  points: WeeklyTrendPoint[];
  /** Fixed height of the chart canvas (defaults to 160) */
  height?: number;
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}
