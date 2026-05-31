import React from "react";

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
