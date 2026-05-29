import React from "react";
import { textColors, borderColors, scoreColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";
import { LoadingSkeleton } from "../LoadingSkeleton";
import { injectStyles } from "../../utils/injectStyles";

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

/**
 * MetricTile represents a quality sub-score or performance stat.
 * Leverages micro-shadows, hover animations, and auto-calculates trend arrows.
 */
export const MetricTile: React.FC<MetricTileProps> = ({
  label,
  value,
  previousValue,
  trend,
  isLoading = false,
  onClick,
  className = "",
  style,
}) => {
  injectStyles();

  if (isLoading) {
    return (
      <div className={`jeip-metric-tile ${className}`} style={{ ...style, cursor: "default" }}>
        <LoadingSkeleton width={60} height={12} />
        <LoadingSkeleton width={40} height={20} style={{ marginTop: "4px" }} />
      </div>
    );
  }

  // Derive trend arrow and color
  let activeTrend: "up" | "down" | "flat" = "flat";
  let trendColor: string = textColors.subtle;
  let trendArrow = "•";

  const numValue = typeof value === "number" ? value : parseFloat(value);

  if (trend) {
    activeTrend = trend;
  } else if (typeof previousValue === "number" && !isNaN(numValue)) {
    const diff = numValue - previousValue;
    if (diff > 0) activeTrend = "up";
    else if (diff < 0) activeTrend = "down";
  }

  if (activeTrend === "up") {
    trendColor = scoreColors.high; // Up is good (improvement) = Green
    trendArrow = "▲";
  } else if (activeTrend === "down") {
    trendColor = scoreColors.low;  // Down is bad (decline) = Red
    trendArrow = "▼";
  }

  return (
    <div
      className={`jeip-metric-tile ${className}`}
      onClick={onClick}
      style={{ ...style }}
      role={onClick ? "button" : "presentation"}
      tabIndex={onClick ? 0 : undefined}
      aria-label={`${label} metric: ${value}${activeTrend !== "flat" ? `. Trend: ${activeTrend}` : ""}`}
    >
      {/* Label */}
      <span
        style={{
          fontFamily: fontFamily.sans,
          fontSize: "10px",
          fontWeight: fontWeight.bold,
          color: textColors.subtle,
          textTransform: "uppercase",
          letterSpacing: "0.5px",
        }}
      >
        {label}
      </span>

      {/* Value & Trend Row */}
      <div
        style={{
          display: "flex",
          alignItems: "baseline",
          gap: "6px",
        }}
      >
        <span
          style={{
            fontSize: fontSize.lg,
            fontWeight: fontWeight.bold,
            color: textColors.default,
          }}
        >
          {value}
        </span>

        {/* Trend Indicator */}
        {activeTrend !== "flat" && (
          <span
            style={{
              fontSize: "10px",
              fontWeight: fontWeight.bold,
              color: trendColor,
              display: "inline-flex",
              alignItems: "center",
            }}
            title={activeTrend === "up" ? "Improved" : "Declined"}
          >
            {trendArrow}
          </span>
        )}
      </div>
    </div>
  );
};
