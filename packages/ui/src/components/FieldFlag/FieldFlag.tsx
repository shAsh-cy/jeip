import React from "react";
import { textColors, borderColors, scoreColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";

export interface FieldFlagProps {
  /** The name of the ticket field containing the failure, e.g. "description" */
  field: string;
  /** Severity level: HIGH (red), MEDIUM (amber), LOW (grey/blue) */
  severity: "HIGH" | "MEDIUM" | "LOW";
  /** Instructional failure message */
  message: string;
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}

/**
 * FieldFlag renders a premium completeness violation card.
 * Uses a left border accent colored by severity and clear structured text elements.
 */
export const FieldFlag: React.FC<FieldFlagProps> = ({
  field,
  severity,
  message,
  className = "",
  style,
}) => {
  // Map severity to semantic colors
  const severityColorMap = {
    HIGH: scoreColors.low,       // Red (#DE350B)
    MEDIUM: scoreColors.medium,   // Amber (#FFAB00)
    LOW: "#0052CC",               // Blue/Brand (#0052CC)
  };

  const severityBgMap = {
    HIGH: "rgba(222, 53, 11, 0.05)",
    MEDIUM: "rgba(255, 171, 0, 0.05)",
    LOW: "rgba(0, 82, 204, 0.04)",
  };

  const activeColor = severityColorMap[severity] || severityColorMap.LOW;
  const activeBg = severityBgMap[severity] || severityBgMap.LOW;

  const flagStyle: React.CSSProperties = {
    fontFamily: fontFamily.sans,
    backgroundColor: activeBg,
    border: `1px solid ${borderColors.default}`,
    borderLeft: `3px solid ${activeColor}`,
    borderRadius: "3px",
    padding: `${spacing.xs} ${spacing.sm}`,
    display: "flex",
    flexDirection: "column",
    gap: "2px",
    marginBottom: spacing.xs,
    alignItems: "flex-start",
    textAlign: "left",
    ...style,
  };

  return (
    <div
      className={className}
      style={flagStyle}
      role="alert"
      aria-label={`Completeness issue for field ${field}. Severity: ${severity}`}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: spacing.xs,
          flexWrap: "wrap",
        }}
      >
        <span
          style={{
            fontSize: "10px",
            fontWeight: fontWeight.bold,
            backgroundColor: activeColor,
            color: "#FFFFFF",
            borderRadius: "3px",
            padding: "1px 4px",
            textTransform: "uppercase",
            letterSpacing: "0.5px",
          }}
        >
          {field}
        </span>
        <span
          style={{
            fontSize: "10px",
            fontWeight: fontWeight.bold,
            color: activeColor,
            textTransform: "uppercase",
          }}
        >
          {severity} Severity
        </span>
      </div>
      <p
        style={{
          margin: "4px 0 0 0",
          fontSize: fontSize.sm,
          color: textColors.default,
          lineHeight: 1.4,
        }}
      >
        {message}
      </p>
    </div>
  );
};
