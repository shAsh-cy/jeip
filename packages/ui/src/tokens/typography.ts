/**
 * Typography tokens aligned with Atlassian Design System type scale.
 *
 * Font family defaults to the Atlassian system font stack so the panel
 * matches the host Jira UI without loading extra fonts.
 *
 * @see https://atlassian.design/foundations/typography
 */

export const fontFamily = {
  /** System font stack matching Jira's native UI. */
  sans: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen, Ubuntu, "Fira Sans", "Droid Sans", "Helvetica Neue", sans-serif',
  /** Monospace stack for code snippets and technical values. */
  mono: '"SFMono-Medium", "SF Mono", "Segoe UI Mono", "Roboto Mono", "Ubuntu Mono", Menlo, Consolas, Courier, monospace',
} as const;

export const fontSize = {
  /** 11px — fine print, timestamps, metadata. */
  xs: "11px",
  /** 12px — secondary labels, captions. */
  sm: "12px",
  /** 14px — body text, primary content. */
  md: "14px",
  /** 16px — section headings within the panel. */
  lg: "16px",
  /** 20px — panel title. */
  xl: "20px",
  /** 24px — score display number. */
  xxl: "24px",
} as const;

export const fontWeight = {
  regular: "400",
  medium: "500",
  semibold: "600",
  bold: "700",
} as const;

export const lineHeight = {
  tight: "1.2",
  normal: "1.4",
  relaxed: "1.6",
} as const;

/** Derived types for typography tokens. */
export type FontSizeToken = (typeof fontSize)[keyof typeof fontSize];
export type FontWeightToken = (typeof fontWeight)[keyof typeof fontWeight];
export type LineHeightToken = (typeof lineHeight)[keyof typeof lineHeight];
