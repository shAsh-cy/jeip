import { useState, useEffect } from "react";
import { useDebounce } from "@jeip/ui";
import { JEIPApiClient, TicketFields, IssueType, ScoreResult } from "../api/client";

/**
 * Computes a stable SHA-256 hex hash from a text string using browser Web Crypto.
 */
async function computeHash(text: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(text);
  const hashBuffer = await crypto.subtle.digest("SHA-256", data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
}

/**
 * Serializes fields in a stable sorted key order to ensure identical content
 * maps to identical hashes regardless of object key order.
 */
function serializeFields(fields: TicketFields): string {
  const sortedKeys = Object.keys(fields).sort() as Array<keyof TicketFields>;
  const cleanObj: Record<string, string> = {};
  
  for (const key of sortedKeys) {
    const val = fields[key];
    if (val !== undefined && val !== null) {
      cleanObj[key] = val;
    }
  }
  
  return JSON.stringify(cleanObj);
}

export interface UseTicketScoringProps {
  ticketId: string;
  projectKey: string;
  issueType: IssueType;
  ticketFields: TicketFields;
  apiClient: JEIPApiClient;
}

export interface UseTicketScoringResult {
  scoreResult: ScoreResult | null;
  isLoading: boolean;
  error: string | null;
  contentHash: string;
}

/**
 * useTicketScoring manages the async, debounced scoring pipeline.
 * Auto-calculates SHA-256 digests and caches results in-memory.
 */
export function useTicketScoring({
  ticketId,
  projectKey,
  issueType,
  ticketFields,
  apiClient,
}: UseTicketScoringProps): UseTicketScoringResult {
  const debouncedFields = useDebounce(ticketFields, 2000);

  const [contentHash, setContentHash] = useState<string>("");
  const [scoreResult, setScoreResult] = useState<ScoreResult | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // 1. Listen for debounced changes and compute hash
  useEffect(() => {
    if (!ticketId || !projectKey) {
      return;
    }

    let active = true;
    const serialized = serializeFields(debouncedFields);
    
    // Hash fields + metadata to bind changes to the current ticket scope
    const combinedText = `${ticketId}:${projectKey}:${issueType}:${serialized}`;

    computeHash(combinedText).then((hash) => {
      if (active) {
        setContentHash(hash);
      }
    });

    return () => {
      active = false;
    };
  }, [debouncedFields, ticketId, projectKey, issueType]);

  // 2. Fetch scores when hash updates
  useEffect(() => {
    if (!contentHash || !ticketId || !projectKey) {
      return;
    }

    let active = true;
    setIsLoading(true);
    setError(null);

    const runScoring = async () => {
      try {
        const result = await apiClient.scoreTicket({
          ticket_id: ticketId,
          project_key: projectKey,
          issue_type: issueType,
          content_hash: contentHash,
          fields: debouncedFields,
        });

        if (active) {
          setScoreResult(result);
          setIsLoading(false);
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : String(err));
          setIsLoading(false);
        }
      }
    };

    runScoring();

    return () => {
      active = false;
    };
  }, [contentHash, ticketId, projectKey, issueType, apiClient]);

  return {
    scoreResult,
    isLoading,
    error,
    contentHash,
  };
}
