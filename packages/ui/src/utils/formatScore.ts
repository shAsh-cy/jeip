/**
 * Formats a numeric score for display.
 *
 * Rounds to the nearest integer and returns a string. Scores are
 * displayed without decimal places because fractional precision
 * implies false accuracy in a heuristic-based scoring system.
 *
 * @param score - The raw numeric score (0–100 range expected).
 * @returns The score as a rounded integer string, e.g. "73".
 */
export function formatScore(score: number): string {
  return Math.round(score).toString();
}
