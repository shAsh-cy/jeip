import React from "react";

export interface ScoreRingProps {
  /** The composite quality score (0 to 100) */
  score: number;
  /** Width and height of the SVG element in pixels (defaults to 120) */
  size?: number;
  /** Thickness of the ring stroke in pixels (defaults to 10) */
  strokeWidth?: number;
  /** If true, shows a pulsing dot and loading indicator inside the ring */
  isPending?: boolean;
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}
