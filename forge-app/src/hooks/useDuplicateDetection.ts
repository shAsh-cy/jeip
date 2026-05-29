import { useState, useEffect } from "react";
import { JEIPApiClient, TicketFields, DuplicateResult } from "../api/client";

export interface UseDuplicateDetectionProps {
  ticketId: string;
  projectKey: string;
  ticketFields: TicketFields;
  contentHash: string;
  apiClient: JEIPApiClient;
}

export interface UseDuplicateDetectionResult {
  duplicateResult: DuplicateResult | null;
  isLoading: boolean;
}

/**
 * useDuplicateDetection queries the backend for potential duplicates using pgvector.
 * Runs completely out-of-band/independently of scoring computations.
 */
export function useDuplicateDetection({
  ticketId,
  projectKey,
  ticketFields,
  contentHash,
  apiClient,
}: UseDuplicateDetectionProps): UseDuplicateDetectionResult {
  const [duplicateResult, setDuplicateResult] = useState<DuplicateResult | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  useEffect(() => {
    if (!contentHash || !ticketId || !projectKey) {
      return;
    }

    let active = true;
    setIsLoading(true);

    // Concatenate summary and description for vector embeddings
    const textSegments: string[] = [];
    if (ticketFields.summary) textSegments.push(`Summary: ${ticketFields.summary}`);
    if (ticketFields.description) textSegments.push(`Description: ${ticketFields.description}`);
    const textContent = textSegments.join("\n") || "Empty ticket fields";

    const runDetection = async () => {
      try {
        const result = await apiClient.findDuplicates({
          ticket_id: ticketId,
          project_key: projectKey,
          content_hash: contentHash,
          content: textContent,
        });

        if (active) {
          setDuplicateResult(result);
          setIsLoading(false);
        }
      } catch (err) {
        console.error("[JEIP useDuplicateDetection] Failed checking near-duplicates:", err);
        if (active) {
          setIsLoading(false);
        }
      }
    };

    runDetection();

    return () => {
      active = false;
    };
  }, [contentHash, ticketId, projectKey, apiClient]); // Runs instantly when contentHash updates!

  return {
    duplicateResult,
    isLoading,
  };
}
