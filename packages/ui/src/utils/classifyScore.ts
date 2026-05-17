/**
 * Score classification tiers.
 *
 * Thresholds are named constants so they can be adjusted from a single
 * location if product requirements change, and so tests can reference
 * the same boundaries.
 */

/** Scores above this value are classified as "high" quality. */
const HIGH_THRESHOLD = 70;

/** Scores at or below this value are classified as "low" quality. */
const LOW_THRESHOLD = 40;

/** The three quality tiers a score can fall into. */
export type ScoreTier = "high" | "medium" | "low";

/**
 * Classifies a numeric score into a quality tier.
 *
 * @param score - The raw numeric score (0–100 range expected).
 * @returns The quality tier: "high" (>70), "medium" (40–70), or "low" (<40).
 */
export function classifyScore(score: number): ScoreTier {
  if (score > HIGH_THRESHOLD) {
    return "high";
  }
  if (score < LOW_THRESHOLD) {
    return "low";
  }
  return "medium";
}
