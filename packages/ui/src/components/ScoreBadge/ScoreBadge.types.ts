import React from "react";

export interface ScoreBadgeProps {
  /** The numeric ticket score (expected 0-100) */
  score: number;
  /** Optional class name override */
  className?: string;
  /** Custom inline style overrides */
  style?: React.CSSProperties;
}
