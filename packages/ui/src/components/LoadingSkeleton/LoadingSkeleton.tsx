import React from "react";
import { injectStyles } from "../../utils/injectStyles";

export interface LoadingSkeletonProps {
  /** Width of the skeleton, e.g., '100%' or 120 (defaults to '100%') */
  width?: string | number;
  /** Height of the skeleton, e.g., '16px' or 24 (defaults to '16px') */
  height?: string | number;
  /** Border radius of the skeleton, e.g., '3px' (defaults to '3px') */
  borderRadius?: string | number;
  /** Custom className to apply to the container */
  className?: string;
  /** Inline style overrides */
  style?: React.CSSProperties;
}

/**
 * LoadingSkeleton renders an animated pulsing shimmer card placeholder.
 * Used to represent elements in a loading state.
 */
export const LoadingSkeleton: React.FC<LoadingSkeletonProps> = ({
  width = "100%",
  height = "16px",
  borderRadius = "3px",
  className = "",
  style,
}) => {
  // Ensure the shimmer keyframes and classes are injected into head
  injectStyles();

  const customStyle: React.CSSProperties = {
    width: typeof width === "number" ? `${width}px` : width,
    height: typeof height === "number" ? `${height}px` : height,
    borderRadius: typeof borderRadius === "number" ? `${borderRadius}px` : borderRadius,
    ...style,
  };

  return (
    <span
      className={`jeip-skeleton ${className}`}
      style={customStyle}
      role="progressbar"
      aria-busy="true"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label="Loading..."
    />
  );
};
