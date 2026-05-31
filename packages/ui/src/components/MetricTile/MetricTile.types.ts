import React from "react";

export interface MetricTileProps {
  /** Label describing the sub-score dimension, e.g. "Clarity" */
  label: string;
  /** Primary metric value, e.g. 84 or "N/A" */
  value: number | string;
  /** Previous metric value to calculate trends, e.g. 72 */
  previousValue?: number;
  /** If provided, sets the trend arrow directly (improvement or decline) */
  trend?: "up" | "down" | "flat";
  /** If true, renders skeleton blocks */
  isLoading?: boolean;
  /** Click handler for interaction */
  onClick?: () => void;
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}
