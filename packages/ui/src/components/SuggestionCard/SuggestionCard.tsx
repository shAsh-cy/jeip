import React, { useState } from "react";
import { textColors, borderColors, scoreColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";
import { injectStyles } from "../../utils/injectStyles";

export interface AISuggestion {
  field: string;
  severity: "HIGH" | "MEDIUM" | "LOW";
  confidence: "HIGH" | "MEDIUM" | "LOW";
  issue: string;
  suggestion: string;
  rewrite?: string | null;
}

export interface SuggestionCardProps {
  /** The server-side recommendation data */
  suggestion: AISuggestion;
  /** The current value of this field in the Jira ticket (for diff comparison) */
  originalValue?: string | null;
  /** Optional class name */
  className?: string;
  /** Optional inline style override */
  style?: React.CSSProperties;
}

/**
 * SuggestionCard is a premium collapsible accordion presenting AI-generated rewrites.
 * Displays high-level status tags in the header and side-by-side diff blocks in the body.
 */
export const SuggestionCard: React.FC<SuggestionCardProps> = ({
  suggestion,
  originalValue = "",
  className = "",
  style,
}) => {
  injectStyles();
  const [isExpanded, setIsExpanded] = useState(false);

  const { field, severity, confidence, issue, suggestion: recText, rewrite } = suggestion;

  // Map severity to tag colors
  const severityColors = {
    HIGH: scoreColors.low,
    MEDIUM: scoreColors.medium,
    LOW: "#0052CC",
  };

  // Map confidence to friendly labels and colors
  const confidenceColors = {
    HIGH: "#36B37E",
    MEDIUM: "#FFAB00",
    LOW: "#6B778C",
  };

  const handleToggle = (e: React.KeyboardEvent | React.MouseEvent) => {
    // Enable keyboard accessibility
    if ("key" in e && e.key !== "Enter" && e.key !== " ") {
      return;
    }
    e.preventDefault();
    setIsExpanded(!isExpanded);
  };

  return (
    <div
      className={`jeip-suggestion-card ${className}`}
      style={{ fontFamily: fontFamily.sans, ...style }}
    >
      {/* Header (Accordion Toggle) */}
      <div
        className="jeip-suggestion-header jeip-focusable"
        role="button"
        aria-expanded={isExpanded}
        tabIndex={0}
        onClick={handleToggle}
        onKeyDown={handleToggle}
        aria-label={`Suggestions for field: ${field}. Severity: ${severity}. Confidence: ${confidence}. Click to ${isExpanded ? "collapse" : "expand"}.`}
      >
        <div style={{ display: "flex", alignItems: "center", gap: spacing.sm, flexWrap: "wrap" }}>
          {/* Field Label */}
          <span
            style={{
              fontSize: "12px",
              fontWeight: fontWeight.bold,
              color: textColors.default,
              textTransform: "capitalize",
            }}
          >
            {field}
          </span>

          {/* Severity Tag */}
          <span
            style={{
              fontSize: "10px",
              fontWeight: fontWeight.semibold,
              color: severityColors[severity] || textColors.subtle,
              backgroundColor: `${severityColors[severity]}12`,
              border: `1px solid ${severityColors[severity]}30`,
              borderRadius: "3px",
              padding: "1px 6px",
              textTransform: "uppercase",
            }}
          >
            {severity}
          </span>

          {/* Confidence Tag */}
          <span
            style={{
              fontSize: "10px",
              fontWeight: fontWeight.semibold,
              color: confidenceColors[confidence] || textColors.subtle,
              backgroundColor: `${confidenceColors[confidence]}12`,
              border: `1px solid ${confidenceColors[confidence]}30`,
              borderRadius: "3px",
              padding: "1px 6px",
              textTransform: "uppercase",
            }}
            title="AI model confidence score"
          >
            {confidence} Confidence
          </span>
        </div>

        {/* Accordion Arrow Indicator */}
        <span
          style={{
            transform: isExpanded ? "rotate(180deg)" : "rotate(0deg)",
            transition: "transform 0.2s ease",
            fontSize: "16px",
            color: textColors.subtle,
            lineHeight: 1,
          }}
          aria-hidden="true"
        >
          ▼
        </span>
      </div>

      {/* Accordion Body (Collapsible Area) */}
      {isExpanded && (
        <div className="jeip-suggestion-content">
          <div style={{ padding: spacing.md, borderTop: `1px solid ${borderColors.default}` }}>
            {/* Issue Explanation */}
            <div style={{ marginBottom: spacing.sm, textAlign: "left" }}>
              <h4
                style={{
                  margin: 0,
                  fontSize: fontSize.xs,
                  fontWeight: fontWeight.bold,
                  color: textColors.subtle,
                  textTransform: "uppercase",
                  letterSpacing: "0.5px",
                }}
              >
                Identified Quality Issue
              </h4>
              <p
                style={{
                  margin: "4px 0 0 0",
                  fontSize: fontSize.sm,
                  color: textColors.default,
                  lineHeight: 1.4,
                }}
              >
                {issue}
              </p>
            </div>

            {/* Actionable Suggestion */}
            <div style={{ marginBottom: rewrite ? spacing.md : 0, textAlign: "left" }}>
              <h4
                style={{
                  margin: 0,
                  fontSize: fontSize.xs,
                  fontWeight: fontWeight.bold,
                  color: textColors.subtle,
                  textTransform: "uppercase",
                  letterSpacing: "0.5px",
                }}
              >
                Actionable Recommendation
              </h4>
              <p
                style={{
                  margin: "4px 0 0 0",
                  fontSize: fontSize.sm,
                  color: textColors.default,
                  lineHeight: 1.4,
                }}
              >
                {recText}
              </p>
            </div>

            {/* Side-by-Side Diff Panels */}
            {rewrite && (
              <div style={{ textAlign: "left" }}>
                <h4
                  style={{
                    margin: `0 0 ${spacing.xs} 0`,
                    fontSize: fontSize.xs,
                    fontWeight: fontWeight.bold,
                    color: textColors.subtle,
                    textTransform: "uppercase",
                    letterSpacing: "0.5px",
                  }}
                >
                  Proposed Content Correction
                </h4>

                <div className="jeip-diff-container">
                  {/* Original Panel */}
                  <div>
                    <div
                      style={{
                        fontSize: "10px",
                        fontWeight: fontWeight.bold,
                        color: textColors.subtle,
                        marginBottom: "4px",
                      }}
                    >
                      ORIGINAL VALUE
                    </div>
                    <div className="jeip-diff-panel jeip-diff-original">
                      {originalValue && originalValue.trim() !== "" ? originalValue : "(Field was empty)"}
                    </div>
                  </div>

                  {/* Rewrite Panel */}
                  <div>
                    <div
                      style={{
                        fontSize: "10px",
                        fontWeight: fontWeight.bold,
                        color: textColors.success,
                        marginBottom: "4px",
                      }}
                    >
                      AI PROPOSED REWRITE
                    </div>
                    <div className="jeip-diff-panel jeip-diff-suggested">
                      {rewrite}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
