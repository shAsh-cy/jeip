import React from "react";
import { classifyScore } from "../../utils/classifyScore";
import { formatScore } from "../../utils/formatScore";
import { scoreColors, textColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";

export interface ScoreBadgeProps {
  /** The numeric ticket score (expected 0-100) */
  score: number;
  /** Optional class name override */
  className?: string;
  /** Custom inline style overrides */
  style?: React.CSSProperties;
}

/**
 * ScoreBadge renders a polished compact status pill representing a ticket's quality tier.
 * Combines light translucent backgrounds with bold semantic text matching the score tier.
 */
export const ScoreBadge: React.FC<ScoreBadgeProps> = ({
  score,
  className = "",
  style,
}) => {
  const tier = classifyScore(score);
  const color = scoreColors[tier];

  // Map tier to a highly accessible background color with 12% opacity
  const backgroundColorMap = {
    high: "rgba(54, 179, 126, 0.12)",   // Success green translucent
    medium: "rgba(255, 171, 0, 0.15)",   // Warning amber translucent
    low: "rgba(222, 53, 11, 0.12)",      // Danger red translucent
  };

  const badgeStyle: React.CSSProperties = {
    fontFamily: fontFamily.sans,
    fontSize: fontSize.xs,
    fontWeight: fontWeight.bold,
    color: color,
    backgroundColor: backgroundColorMap[tier],
    borderRadius: "10px",
    padding: `${spacing.xxs} ${spacing.xs}`,
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    textTransform: "uppercase",
    letterSpacing: "0.5px",
    border: `1px solid ${color}40`, // 25% opacity border for visual definition
    ...style,
  };

  const tierLabels = {
    high: "Optimal",
    medium: "Needs Review",
    low: "Poor Quality",
  };

  return (
    <span
      className={className}
      style={badgeStyle}
      title={`Quality tier: ${tierLabels[tier]} (${formatScore(score)}/100)`}
      aria-label={`Ticket score: ${formatScore(score)} out of 100, Tier: ${tierLabels[tier]}`}
    >
      {formatScore(score)} – {tierLabels[tier]}
    </span>
  );
};
