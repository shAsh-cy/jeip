import React, { useState, useEffect } from "react";
import ReactDOM from "react-dom";
import {
  ErrorBoundary,
  ScoreRing,
  MetricTile,
  FieldFlag,
  SuggestionCard,
  DuplicateCard,
  LoadingSkeleton,
  injectStyles,
  spacing,
  fontFamily,
  fontSize,
  fontWeight,
  textColors,
} from "@jeip/ui";
import { JEIPApiClient, TicketFields, IssueType } from "./api/client";
import { useTicketScoring } from "./hooks/useTicketScoring";
import { useDuplicateDetection } from "./hooks/useDuplicateDetection";

// Instruct TS compiler about dynamic CommonJS require inside standard web iframe contexts
declare const require: any;

// Dynamic fallback check if running outside Atlassian Forge container (e.g. Jest tests)
const mockProductContext = {
  extension: {
    issue: {
      key: "PROJ-101",
      id: "10001",
      type: "STORY" as IssueType,
    },
    project: {
      key: "PROJ",
      id: "10000",
    },
  },
};

// Instantiate the API client targeting the local development backend gateway
const BACKEND_URL = "http://localhost:8000";
const apiClient = new JEIPApiClient(BACKEND_URL);

/**
 * Main Issue Panel component implementing JEIP evaluation widgets.
 */
export const JEIPPanel: React.FC = () => {
  injectStyles();

  // Read current context details from Forge SDK where available
  let issueKey = "PROJ-101";
  let projectKey = "PROJ";
  let issueType: IssueType = "STORY";

  try {
    // Attempt standard Forge Custom UI hooks
    // We import dynamically or mock safely to prevent crash outside of Forge environment
    const bridge = require("@forge/bridge");
    const reactSdk = require("@forge/react");
    
    if (reactSdk && typeof reactSdk.useProductContext === "function") {
      const context = reactSdk.useProductContext();
      if (context?.extension?.issue) {
        issueKey = context.extension.issue.key;
        issueType = context.extension.issue.type as IssueType;
      }
      if (context?.extension?.project) {
        projectKey = context.extension.project.key;
      }
    }
  } catch {
    // Fall back to default mock references if bridge load throws (e.g. testing)
    issueKey = mockProductContext.extension.issue.key;
    issueType = mockProductContext.extension.issue.type;
    projectKey = mockProductContext.extension.project.key;
  }

  const [ticketFields, setTicketFields] = useState<TicketFields>({
    summary: "",
    description: "",
    reproduction_steps: "",
    severity: "MEDIUM",
  });

  // Pull field values using Forge's view.getContext() on mount
  useEffect(() => {
    let active = true;
    
    const readJiraFields = async () => {
      try {
        const bridge = require("@forge/bridge");
        if (bridge && bridge.view && typeof bridge.view.getContext === "function") {
          const context = await bridge.view.getContext();
          
          // Request complete ticket body fields via Jira REST API
          if (bridge.requestJira && context?.extension?.issue?.key) {
            const response = await bridge.requestJira(`/rest/api/3/issue/${context.extension.issue.key}`);
            const issueData = await response.json();
            const f = issueData.fields || {};
            
            if (active) {
              setTicketFields({
                summary: f.summary || "",
                description: typeof f.description === "string" ? f.description : (f.description?.text || ""),
                reproduction_steps: f.customfield_10010 || "", // Standard custom field mock identifier
                severity: f.priority?.name || "MEDIUM",
                component: f.components?.[0]?.name || "",
                acceptance_criteria: f.customfield_10011 || "",
                story_points: f.customfield_10002?.toString() || "",
                assignee: f.assignee?.displayName || "",
              });
            }
          }
        }
      } catch (err) {
        console.warn("[JEIP index] Falling back to default ticket fields state:", err);
      }
    };

    readJiraFields();
    
    return () => {
      active = false;
    };
  }, []);

  // 1. Two-phase Async Ticket Quality Scoring Pipeline
  const { scoreResult, isLoading: isScoringLoading, error: scoringError, contentHash } = useTicketScoring({
    ticketId: issueKey,
    projectKey: projectKey,
    issueType: issueType,
    ticketFields: ticketFields,
    apiClient: apiClient,
  });

  // 2. Independent, out-of-band pgvector Duplicate Detection Pipeline
  const { duplicateResult, isLoading: isDuplicateLoading } = useDuplicateDetection({
    ticketId: issueKey,
    projectKey: projectKey,
    ticketFields: ticketFields,
    contentHash: contentHash,
    apiClient: apiClient,
  });

  const subScores = scoreResult?.sub_scores;
  const flags = scoreResult?.rule_flags || [];
  const suggestions = scoreResult?.ai_suggestions || [];
  const aiError = scoreResult?.ai_error;

  return (
    <div
      style={{
        fontFamily: fontFamily.sans,
        backgroundColor: "transparent",
        color: textColors.default,
        display: "flex",
        flexDirection: "column",
        gap: spacing.md, // Consistent 16px section spacing
        padding: "4px",
      }}
    >
      {/* a. Score & Centered ScoreRing Section */}
      <section
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: spacing.sm,
          width: "100%",
        }}
        aria-label="Quality Scores"
      >
        <ScoreRing score={scoreResult?.total_score || 0} isPending={isScoringLoading} />

        {/* AI suggestions unavailable banner - small and non-intrusive below ring */}
        {aiError && (
          <div
            style={{
              backgroundColor: "rgba(255, 171, 0, 0.08)",
              border: "1px solid #FFAB00",
              borderRadius: "3px",
              padding: "6px 12px",
              fontSize: "11px",
              fontWeight: fontWeight.medium,
              color: "#BF8F00",
              width: "100%",
              boxSizing: "border-box",
              textAlign: "center",
            }}
            role="alert"
          >
            AI suggestions unavailable — showing field checks only
          </div>
        )}

        {/* Five sub-score breakdown MetricTiles in a single row */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(5, 1fr)",
            gap: spacing.xxs,
            width: "100%",
          }}
        >
          <MetricTile label="Compl" value={subScores ? subScores.completeness : "–"} isLoading={isScoringLoading} />
          <MetricTile label="Clar" value={subScores?.clarity !== undefined && subScores?.clarity !== null ? subScores.clarity : "–"} isLoading={isScoringLoading} />
          <MetricTile label="Action" value={subScores?.actionability !== undefined && subScores?.actionability !== null ? subScores.actionability : "–"} isLoading={isScoringLoading} />
          <MetricTile label="Reprod" value={subScores?.reproducibility !== undefined && subScores?.reproducibility !== null ? subScores.reproducibility : "–"} isLoading={isScoringLoading} />
          <MetricTile label="Specif" value={subScores?.specificity !== undefined && subScores?.specificity !== null ? subScores.specificity : "–"} isLoading={isScoringLoading} />
        </div>
      </section>

      {/* b. Rule Flags Section - Heading lowercase with upper letter spacing matching Jira native sidebar */}
      {flags.length > 0 && (
        <section style={{ display: "flex", flexDirection: "column", gap: spacing.xs }}>
          <h4
            style={{
              margin: 0,
              fontSize: fontSize.sm,
              fontWeight: fontWeight.bold,
              color: textColors.subtle,
              textTransform: "uppercase",
              letterSpacing: "0.8px",
              textAlign: "left",
            }}
          >
            Field checks
          </h4>
          <div style={{ display: "flex", flexDirection: "column" }}>
            {flags.map((flag, i) => (
              <FieldFlag key={i} field={flag.field} severity={flag.severity} message={flag.message} />
            ))}
          </div>
        </section>
      )}

      {/* c. AI Suggestions Section */}
      <section style={{ display: "flex", flexDirection: "column", gap: spacing.xs }}>
        <h4
          style={{
            margin: 0,
            fontSize: fontSize.sm,
            fontWeight: fontWeight.bold,
            color: textColors.subtle,
            textTransform: "uppercase",
            letterSpacing: "0.8px",
            textAlign: "left",
          }}
        >
          Suggestions
        </h4>

        {isScoringLoading ? (
          <div style={{ display: "flex", flexDirection: "column", gap: spacing.xs }}>
            <LoadingSkeleton height={38} />
            <LoadingSkeleton height={38} />
          </div>
        ) : suggestions.length > 0 ? (
          <div style={{ display: "flex", flexDirection: "column" }}>
            {suggestions.map((sug, i) => (
              <SuggestionCard
                key={i}
                suggestion={sug}
                originalValue={ticketFields[sug.field as keyof TicketFields] || ""}
              />
            ))}
          </div>
        ) : (
          <div
            style={{
              fontSize: fontSize.sm,
              color: textColors.subtle,
              fontStyle: "italic",
              textAlign: "left",
            }}
          >
            {scoringError ? "Could not retrieve recommendations." : "No suggestions available."}
          </div>
        )}
      </section>

      {/* d. Duplicate Detection Section */}
      <section style={{ display: "flex", flexDirection: "column" }}>
        <DuplicateCard duplicateResult={duplicateResult} isLoading={isDuplicateLoading} />
      </section>
    </div>
  );
};

// Top-level application layout wrapper implementing standard error boundaries
export function App(): React.ReactElement {
  return (
    <ErrorBoundary>
      <JEIPPanel />
    </ErrorBoundary>
  );
}

// Mount the components inside the iframe DOM root standard element
const rootElement = document.getElementById("root");
if (rootElement) {
  ReactDOM.render(
    <React.StrictMode>
      <App />
    </React.StrictMode>,
    rootElement
  );
}
