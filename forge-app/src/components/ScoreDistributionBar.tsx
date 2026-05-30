/**
 * ScoreDistributionBar — inline SVG stacked horizontal bar.
 *
 * Renders the five quality tiers (0–20 through 81–100) as proportional
 * segments with hover tooltips. Zero-width segments are omitted to
 * prevent degenerate SVG rendering.
 *
 * Uses a curated five-color palette from red → green to visually
 * communicate quality distribution at a glance.
 */

import React, { useState } from "react";
import { textColors } from "@jeip/ui";
import { fontFamily, fontSize, fontWeight } from "@jeip/ui";
import { ScoreDistribution } from "../api/client";

/** Tier descriptor mapping distribution field to label and color. */
interface TierDescriptor {
  readonly key: keyof ScoreDistribution;
  readonly label: string;
  readonly color: string;
}

/**
 * Ordered from worst to best — reading left-to-right maps to
 * quality improvement, matching the bar's visual narrative.
 */
const TIERS: readonly TierDescriptor[] = [
  { key: "range_0_20", label: "0–20", color: "#DE350B" },
  { key: "range_21_40", label: "21–40", color: "#FF5630" },
  { key: "range_41_60", label: "41–60", color: "#FFAB00" },
  { key: "range_61_80", label: "61–80", color: "#36B37E" },
  { key: "range_81_100", label: "81–100", color: "#00875A" },
] as const;

export interface ScoreDistributionBarProps {
  distribution: ScoreDistribution;
  /** Bar height in px (defaults to 28) */
  height?: number;
}

export const ScoreDistributionBar: React.FC<ScoreDistributionBarProps> = ({
  distribution,
  height = 28,
}) => {
  const [hoveredTier, setHoveredTier] = useState<string | null>(null);

  const total = TIERS.reduce((sum, t) => sum + distribution[t.key], 0);

  if (total === 0) {
    return (
      <div
        style={{
          fontFamily: fontFamily.sans,
          fontSize: fontSize.sm,
          color: textColors.subtle,
          fontStyle: "italic",
          textAlign: "center",
          padding: "8px 0",
        }}
      >
        No score distribution data available.
      </div>
    );
  }

  // Build segments with cumulative x-offsets for SVG rect positioning
  const svgWidth = 400; // Nominal viewBox width; scales via 100% container
  const barRadius = 4;

  interface Segment {
    tier: TierDescriptor;
    count: number;
    percentage: number;
    x: number;
    width: number;
  }

  let cumulativeX = 0;
  const segments: Segment[] = [];

  for (const tier of TIERS) {
    const count = distribution[tier.key];
    if (count === 0) continue; // Skip zero segments

    const percentage = (count / total) * 100;
    const segWidth = (count / total) * svgWidth;

    segments.push({
      tier,
      count,
      percentage,
      x: cumulativeX,
      width: segWidth,
    });

    cumulativeX += segWidth;
  }

  return (
    <div
      style={{
        fontFamily: fontFamily.sans,
        width: "100%",
        display: "flex",
        flexDirection: "column",
        gap: "8px",
      }}
    >
      {/* SVG Bar */}
      <div style={{ position: "relative", width: "100%" }}>
        <svg
          viewBox={`0 0 ${svgWidth} ${height}`}
          width="100%"
          height={height}
          style={{ display: "block", borderRadius: `${barRadius}px`, overflow: "hidden" }}
          role="img"
          aria-label="Score distribution bar chart"
        >
          {segments.map((seg, i) => {
            const isHovered = hoveredTier === seg.tier.key;

            return (
              <rect
                key={seg.tier.key}
                x={seg.x}
                y={0}
                width={seg.width}
                height={height}
                fill={seg.tier.color}
                opacity={hoveredTier === null || isHovered ? 1 : 0.45}
                style={{ transition: "opacity 0.2s ease" }}
                onMouseEnter={() => setHoveredTier(seg.tier.key)}
                onMouseLeave={() => setHoveredTier(null)}
              />
            );
          })}
        </svg>

        {/* Floating tooltip on hover */}
        {hoveredTier && (() => {
          const seg = segments.find(s => s.tier.key === hoveredTier);
          if (!seg) return null;

          // Position tooltip at the horizontal center of the hovered segment
          const tooltipLeftPct = ((seg.x + seg.width / 2) / svgWidth) * 100;

          return (
            <div
              style={{
                position: "absolute",
                left: `${tooltipLeftPct}%`,
                top: `${height + 6}px`,
                transform: "translateX(-50%)",
                backgroundColor: "#172B4D",
                color: "#FFFFFF",
                padding: "4px 10px",
                borderRadius: "4px",
                fontSize: "11px",
                fontWeight: fontWeight.semibold,
                whiteSpace: "nowrap",
                pointerEvents: "none",
                zIndex: 10,
                boxShadow: "0 2px 8px rgba(0,0,0,0.15)",
              }}
            >
              {seg.tier.label}: {seg.count} tickets ({Math.round(seg.percentage)}%)
            </div>
          );
        })()}
      </div>

      {/* Legend strip below the bar */}
      <div
        style={{
          display: "flex",
          justifyContent: "center",
          gap: "12px",
          flexWrap: "wrap",
        }}
      >
        {TIERS.map((tier) => {
          const count = distribution[tier.key];
          if (count === 0) return null;

          return (
            <div
              key={tier.key}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "4px",
                fontSize: "10px",
                color: textColors.subtle,
                fontWeight: fontWeight.medium,
              }}
            >
              <span
                style={{
                  display: "inline-block",
                  width: "8px",
                  height: "8px",
                  borderRadius: "2px",
                  backgroundColor: tier.color,
                }}
              />
              {tier.label}
            </div>
          );
        })}
      </div>
    </div>
  );
};
