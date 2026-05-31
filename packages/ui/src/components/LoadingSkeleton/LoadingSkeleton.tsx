import React from "react";
import { injectStyles } from "../../utils/injectStyles";

import { LoadingSkeletonProps } from "./LoadingSkeleton.types";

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
