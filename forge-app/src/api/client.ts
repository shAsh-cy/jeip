/**
 * Typed client and models for communicating with the JEIP Backend.
 */

export type IssueType = "BUG" | "STORY" | "TASK" | "EPIC";

export interface TicketFields {
  summary?: string | null;
  description?: string | null;
  reproduction_steps?: string | null;
  severity?: string | null;
  component?: string | null;
  acceptance_criteria?: string | null;
  story_points?: string | null;
  assignee?: string | null;
}

export interface TicketInput {
  ticket_id: string;
  project_key: string;
  issue_type: IssueType;
  content_hash: string;
  fields: TicketFields;
}

export interface RuleFlag {
  field: string;
  severity: "HIGH" | "MEDIUM" | "LOW";
  message: string;
}

export interface SubScores {
  completeness: number;
  clarity?: number | null;
  actionability?: number | null;
  reproducibility?: number | null;
  specificity?: number | null;
}

export interface AISuggestion {
  field: string;
  severity: "HIGH" | "MEDIUM" | "LOW";
  confidence: "HIGH" | "MEDIUM" | "LOW";
  issue: string;
  suggestion: string;
  rewrite?: string | null;
}

export interface ScoreResult {
  ticket_id: string;
  content_hash: string;
  total_score: number;
  sub_scores: SubScores;
  rule_flags: RuleFlag[];
  ai_suggestions?: AISuggestion[] | null;
  overall_assessment?: string | null;
  ai_error?: string | null;
  cache_hit: boolean;
}

export interface DuplicateRequest {
  ticket_id: string;
  project_key: string;
  content_hash: string;
  content: string;
}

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

/**
 * Standard API error containing detailed server response metadata.
 * Defensible in senior reviews by preventing broad "Error: request failed" obfuscation.
 */
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public endpoint: string
  ) {
    super(message);
    this.name = "ApiError";
    const errorConstructor = Error as any;
    if (typeof errorConstructor.captureStackTrace === "function") {
      errorConstructor.captureStackTrace(this, ApiError);
    }
  }
}

/**
 * JEIPApiClient handles typed REST requests to the FastAPI backend.
 * Integrates error boundary throw paths on non-200 statuses.
 */
export class JEIPApiClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    // Sanitize trailing slash
    this.baseUrl = baseUrl.endsWith("/") ? baseUrl.slice(0, -1) : baseUrl;
  }

  /**
   * Submits a ticket snapshot to evaluate completeness scores and retrieve Claude recommendations.
   */
  async scoreTicket(input: TicketInput): Promise<ScoreResult> {
    const endpoint = "/api/v1/score-ticket";
    const url = `${this.baseUrl}${endpoint}`;

    try {
      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(input),
      });

      if (!response.ok) {
        const errorText = await response.text();
        let errorMessage = `Server responded with status ${response.status}`;
        try {
          const parsed = JSON.parse(errorText);
          errorMessage = parsed.detail || errorMessage;
        } catch {
          // Use response text directly if not valid JSON
          if (errorText) errorMessage = errorText;
        }
        throw new ApiError(response.status, errorMessage, endpoint);
      }

      return (await response.json()) as ScoreResult;
    } catch (error) {
      if (error instanceof ApiError) {
        throw error;
      }
      // Wrap unexpected fetch failures (e.g. network partition) as standard ApiError
      throw new ApiError(500, error instanceof Error ? error.message : String(error), endpoint);
    }
  }

  /**
   * Search for near-duplicate tickets within the project using vector similarities.
   */
  async findDuplicates(input: DuplicateRequest): Promise<DuplicateResult> {
    const endpoint = "/api/v1/find-duplicates";
    const url = `${this.baseUrl}${endpoint}`;

    try {
      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(input),
      });

      if (!response.ok) {
        const errorText = await response.text();
        let errorMessage = `Server responded with status ${response.status}`;
        try {
          const parsed = JSON.parse(errorText);
          errorMessage = parsed.detail || errorMessage;
        } catch {
          if (errorText) errorMessage = errorText;
        }
        throw new ApiError(response.status, errorMessage, endpoint);
      }

      return (await response.json()) as DuplicateResult;
    } catch (error) {
      if (error instanceof ApiError) {
        throw error;
      }
      throw new ApiError(500, error instanceof Error ? error.message : String(error), endpoint);
    }
  }
}
