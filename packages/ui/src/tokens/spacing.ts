/**
 * Spacing tokens based on a 4px grid.
 *
 * Atlassian Design System uses an 8px base grid, but a 4px half-grid
 * gives finer control for dense panel UIs like issue panels where
 * vertical space is constrained.
 */

export const spacing = {
  /** 4px — icon-to-text gap, tight inline elements. */
  xxs: "4px",
  /** 8px — default inner padding for compact elements. */
  xs: "8px",
  /** 12px — between related elements in a group. */
  sm: "12px",
  /** 16px — standard padding and gap between sections. */
  md: "16px",
  /** 24px — between distinct content blocks. */
  lg: "24px",
  /** 32px — major section separation. */
  xl: "32px",
  /** 48px — page-level margins. */
  xxl: "48px",
} as const;

/** Derived type for spacing token values. */
export type SpacingToken = (typeof spacing)[keyof typeof spacing];
