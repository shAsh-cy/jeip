import React from "react";
import { textColors, borderColors, scoreColors, surfaceColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";

export interface CommonFailure {
  field_name: string;
  failure_type: string;
  count: number;
  percentage: number;
}

export interface FailureListProps {
  /** Unfiltered list of frequent quality failures from project analytics */
  failures: CommonFailure[];
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}

/**
 * FailureList renders a ranked list of frequent ticket quality failures.
 * Sorts elements internally in descending order and draws proportional horizontal bars.
 */
export const FailureList: React.FC<FailureListProps> = ({
  failures,
  className = "",
  style,
}) => {
  if (!failures || failures.length === 0) {
    return (
      <div
        className={className}
        style={{
          fontFamily: fontFamily.sans,
          padding: spacing.md,
          textAlign: "center",
          border: `1px solid ${borderColors.default}`,
          borderRadius: "4px",
          backgroundColor: "#F4F5F7",
          color: textColors.subtle,
          fontSize: fontSize.sm,
          ...style,
        }}
      >
        No common failures recorded. Project quality is optimal!
      </div>
    );
  }

  // Defensible sorting logic inside presentation component:
  // Sort descending by percentage (and secondary sort by count) to guarantee ranked accuracy
  const sortedFailures = [...failures].sort((a, b) => {
    if (b.percentage !== a.percentage) {
      return b.percentage - a.percentage;
    }
    return b.count - a.count;
  });

  return (
    <div
      className={className}
      style={{
        fontFamily: fontFamily.sans,
        display: "flex",
        flexDirection: "column",
        gap: spacing.sm,
        ...style,
      }}
      aria-label="Ranked project quality issues"
    >
      {sortedFailures.map((fail, index) => {
        // Red color for top failures, orange for mid, grey/blue for tail
        const rank = index + 1;
        let barColor = "#0052CC"; // Default brand blue
        if (rank === 1) barColor = scoreColors.low; // Red for top failure
        else if (rank === 2) barColor = scoreColors.medium; // Amber for second failure

        return (
          <div
            key={`${fail.field_name}-${fail.failure_type}`}
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "4px",
              textAlign: "left",
            }}
          >
            {/* Rank, Title, and Percentage Header */}
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "baseline",
                width: "100%",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "6px", flexWrap: "wrap" }}>
                <span
                  style={{
                    fontSize: fontSize.sm,
                    fontWeight: fontWeight.bold,
                    color: textColors.subtle,
                  }}
                >
                  #{rank}
                </span>
                
                {/* Field Label */}
                <span
                  style={{
                    fontSize: "10px",
                    fontWeight: fontWeight.bold,
                    backgroundColor: surfaceColors.sunken,
                    color: textColors.default,
                    border: `1px solid ${borderColors.default}`,
                    borderRadius: "3px",
                    padding: "1px 4px",
                    textTransform: "uppercase",
                  }}
                >
                  {fail.field_name}
                </span>

                {/* Failure description type */}
                <span
                  style={{
                    fontSize: fontSize.xs,
                    color: textColors.default,
                    fontWeight: fontWeight.medium,
                  }}
                >
                  {fail.failure_type}
                </span>
              </div>

              {/* Quantity Metrics */}
              <span
                style={{
                  fontSize: fontSize.xs,
                  fontWeight: fontWeight.bold,
                  color: textColors.subtle,
                }}
              >
                {Math.round(fail.percentage)}% ({fail.count}x)
              </span>
            </div>

            {/* Proportional horizontal percentage bar */}
            <div
              style={{
                height: "6px",
                width: "100%",
                backgroundColor: "#DFE1E6",
                borderRadius: "3px",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  height: "100%",
                  width: `${fail.percentage}%`,
                  backgroundColor: barColor,
                  borderRadius: "3px",
                  transition: "width 0.6s ease-in-out",
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
};
