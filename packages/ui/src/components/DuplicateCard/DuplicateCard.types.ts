import React from "react";

export interface DuplicateMatch {
  /** The unique identifier of the duplicate ticket (e.g. PROJ-123) */
  ticket_key: string;
  /** The summary or title of the duplicate ticket */
  title: string;
  /** The similarity percentage (0 to 100) calculated via cosine similarity */
  similarity: number;
  /** The issue type (e.g. Bug, Story) */
  issue_type: string;
  /** The created date string of the ticket */
  created: string;
}

export interface DuplicateResult {
  /** The list of duplicate match candidate tickets */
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
