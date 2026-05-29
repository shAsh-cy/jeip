import React from "react";
import { textColors, borderColors, scoreColors, surfaceColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";
import { LoadingSkeleton } from "../LoadingSkeleton";
import { injectStyles } from "../../utils/injectStyles";

export interface DuplicateMatch {
  ticket_key: string;
  title: string;
  similarity: number;
  issue_type: string;
  created: string;
}

export interface DuplicateResult {
  duplicates: DuplicateMatch[];
}

export interface DuplicateCardProps {
  /** The duplicate detection result from pgvector search */
  duplicateResult: DuplicateResult | null;
  /** Whether the duplicate query is active in the background */
  isLoading?: boolean;
  /** Callback when the user clicks a duplicate ticket reference */
  onMatchClick?: (ticketKey: string) => void;
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}

/**
 * DuplicateCard highlights near-duplicate tickets using vector similarity.
 * Renders narrow indicator bars for similarity percentages and supports clean empty states.
 */
export const DuplicateCard: React.FC<DuplicateCardProps> = ({
  duplicateResult,
  isLoading = false,
  onMatchClick,
  className = "",
  style,
}) => {
  injectStyles();

  const handleTicketClick = (e: React.MouseEvent, ticketKey: string) => {
    e.preventDefault();
    if (onMatchClick) {
      onMatchClick(ticketKey);
    } else {
      // Default: Fallback to window navigation inside Jira Custom UI if supported
      console.log(`[JEIP DuplicateCard] Navigate to ticket: ${ticketKey}`);
    }
  };

  const getSimilarityColor = (val: number) => {
    if (val >= 80) return scoreColors.low;      // High similarity = Red/Alert
    if (val >= 60) return scoreColors.medium;   // Medium similarity = Yellow/Warning
    return "#0052CC";                           // Low similarity = Blue/Standard
  };

  const renderContent = () => {
    if (isLoading) {
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: spacing.sm, padding: spacing.md }}>
          <LoadingSkeleton height={32} />
          <LoadingSkeleton height={48} />
          <LoadingSkeleton height={48} />
        </div>
      );
    }

    if (!duplicateResult || !duplicateResult.duplicates || duplicateResult.duplicates.length === 0) {
      return (
        <div
          style={{
            padding: spacing.md,
            textAlign: "center",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: spacing.xs,
          }}
        >
          <span style={{ fontSize: "24px" }} aria-hidden="true">
            🎉
          </span>
          <h4
            style={{
              margin: 0,
              fontSize: fontSize.md,
              fontWeight: fontWeight.semibold,
              color: textColors.success,
            }}
          >
            No Duplicates Detected
          </h4>
          <p
            style={{
              margin: 0,
              fontSize: fontSize.sm,
              color: textColors.subtle,
              lineHeight: 1.4,
            }}
          >
            No similar issues exist in this project. The ticket description and scope appear unique.
          </p>
        </div>
      );
    }

    return (
      <div style={{ display: "flex", flexDirection: "column" }}>
        {duplicateResult.duplicates.map((match) => {
          const barColor = getSimilarityColor(match.similarity);
          
          return (
            <div key={match.ticket_key} className="jeip-duplicate-item">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  width: "100%",
                }}
              >
                {/* Clickable ticket key */}
                <a
                  href={`/browse/${match.ticket_key}`}
                  onClick={(e) => handleTicketClick(e, match.ticket_key)}
                  style={{
                    fontFamily: fontFamily.sans,
                    fontSize: fontSize.sm,
                    fontWeight: fontWeight.bold,
                    color: textColors.brand,
                    textDecoration: "none",
                    cursor: "pointer",
                  }}
                  className="jeip-focusable"
                >
                  {match.ticket_key}
                </a>

                {/* Metadata & Date */}
                <span
                  style={{
                    fontSize: fontSize.xs,
                    color: textColors.subtlest,
                  }}
                >
                  {match.issue_type} • {match.created}
                </span>
              </div>

              {/* Truncated Summary */}
              <div
                style={{
                  fontSize: fontSize.sm,
                  fontWeight: fontWeight.medium,
                  color: textColors.default,
                  whiteSpace: "nowrap",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  textAlign: "left",
                  width: "100%",
                }}
                title={match.title}
              >
                {match.title}
              </div>

              {/* Similarity visual indicator bar */}
              <div style={{ width: "100%", marginTop: "4px" }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: "2px",
                  }}
                >
                  <span
                    style={{
                      fontSize: "10px",
                      fontWeight: fontWeight.bold,
                      color: textColors.subtle,
                    }}
                  >
                    SIMILARITY
                  </span>
                  <span
                    style={{
                      fontSize: "10px",
                      fontWeight: fontWeight.bold,
                      color: barColor,
                    }}
                  >
                    {match.similarity}%
                  </span>
                </div>
                {/* Narrow visual bar */}
                <div
                  style={{
                    height: "4px",
                    width: "100%",
                    backgroundColor: "#DFE1E6",
                    borderRadius: "2px",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      height: "100%",
                      width: `${match.similarity}%`,
                      backgroundColor: barColor,
                      borderRadius: "2px",
                      transition: "width 0.6s ease-in-out",
                    }}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <div
      className={className}
      style={{
        fontFamily: fontFamily.sans,
        border: `1px solid ${borderColors.default}`,
        borderRadius: "4px",
        backgroundColor: surfaceColors.default,
        overflow: "hidden",
        ...style,
      }}
      aria-label="Duplicate issue checking"
    >
      {/* Card Header */}
      <div
        style={{
          padding: `${spacing.sm} ${spacing.md}`,
          borderBottom: `1px solid ${borderColors.default}`,
          backgroundColor: surfaceColors.sunken,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <h3
          style={{
            margin: 0,
            fontSize: fontSize.sm,
            fontWeight: fontWeight.bold,
            color: textColors.default,
            textTransform: "uppercase",
            letterSpacing: "0.5px",
          }}
        >
          Project Duplicates
        </h3>
        {!isLoading && duplicateResult && duplicateResult.duplicates.length > 0 && (
          <span
            style={{
              fontSize: "10px",
              fontWeight: fontWeight.bold,
              backgroundColor: scoreColors.low,
              color: "#FFFFFF",
              borderRadius: "10px",
              padding: "1px 6px",
            }}
          >
            {duplicateResult.duplicates.length} Matches
          </span>
        )}
      </div>

      {/* Card Body */}
      {renderContent()}
    </div>
  );
};
