import React from "react";

export interface AISuggestion {
  /** The specific ticket field this suggestion applies to */
  field: string;
  /** The severity of the quality defect (e.g. HIGH, MEDIUM, LOW) */
  severity: "HIGH" | "MEDIUM" | "LOW";
  /** The model's confidence rating for this recommendation */
  confidence: "HIGH" | "MEDIUM" | "LOW";
  /** Explanation of the identified quality issue */
  issue: string;
  /** Actionable instructions to correct the quality issue */
  suggestion: string;
  /** Complete AI-generated high-quality rewrite text, if applicable */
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
