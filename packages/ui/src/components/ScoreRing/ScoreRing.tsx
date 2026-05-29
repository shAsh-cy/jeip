import React from "react";
import { classifyScore } from "../../utils/classifyScore";
import { formatScore } from "../../utils/formatScore";
import { scoreColors, textColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";
import { injectStyles } from "../../utils/injectStyles";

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

/**
 * ScoreRing presents a premium, animated SVG circle representing the quality score.
 * Color-codes according to the score classification and shows an active pulsing state
 * for background AI evaluations.
 */
export const ScoreRing: React.FC<ScoreRingProps> = ({
  score,
  size = 120,
  strokeWidth = 10,
  isPending = false,
  className = "",
  style,
}) => {
  injectStyles();

  const tier = classifyScore(score);
  const color = scoreColors[tier];
  
  // Calculate SVG circle dimensions
  const center = size / 2;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  const containerStyle: React.CSSProperties = {
    fontFamily: fontFamily.sans,
    position: "relative",
    width: size,
    height: size,
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    ...style,
  };

  return (
    <div className={className} style={containerStyle} aria-live="polite">
      <svg
        width={size}
        height={size}
        style={{ transform: "rotate(-90deg)" }}
        aria-hidden="true"
      >
        {/* Background Track Circle */}
        <circle
          cx={center}
          cy={center}
          r={radius}
          fill="transparent"
          stroke="#DFE1E6"
          strokeWidth={strokeWidth}
        />
        {/* Foreground Progress Circle */}
        <circle
          className="jeip-score-ring-circle"
          cx={center}
          cy={center}
          r={radius}
          fill="transparent"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={`${circumference} ${circumference}`}
          strokeDashoffset={strokeDashoffset}
          strokeLinecap="round"
        />
      </svg>

      {/* Internal Content (Absolute Centering) */}
      <div
        style={{
          position: "absolute",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          textAlign: "center",
        }}
      >
        <span
          style={{
            fontSize: fontSize.xxl,
            fontWeight: fontWeight.bold,
            color: textColors.default,
            lineHeight: 1,
          }}
        >
          {formatScore(score)}
        </span>
        <span
          style={{
            fontSize: fontSize.xs,
            fontWeight: fontWeight.semibold,
            color: textColors.subtle,
            textTransform: "uppercase",
            letterSpacing: "0.5px",
            marginTop: "2px",
          }}
        >
          Score
        </span>

        {/* Pulse Dot for Pending AI Background Runs */}
        {isPending && (
          <div
            style={{
              position: "absolute",
              top: "-18px",
              display: "flex",
              alignItems: "center",
              gap: "4px",
            }}
            title="AI analysis running in background"
          >
            <span className="jeip-pulsing-dot" />
            <span
              style={{
                fontSize: "9px",
                fontWeight: fontWeight.bold,
                color: textColors.brand,
                textTransform: "uppercase",
              }}
            >
              AI
            </span>
          </div>
        )}
      </div>
    </div>
  );
};
