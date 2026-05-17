/**
 * Color tokens following Atlassian Design System naming conventions.
 *
 * Named by semantic role (not visual hue) so the palette can be swapped
 * for dark mode or white-label without changing consumer code.
 *
 * @see https://atlassian.design/foundations/color
 */

/** Score quality tier colors — used by ScoreRing, ScoreBadge, FieldFlag. */
export const scoreColors = {
  high: "#36B37E",
  medium: "#FFAB00",
  low: "#DE350B",
} as const;

/** Semantic surface colors for panel backgrounds and cards. */
export const surfaceColors = {
  default: "#FFFFFF",
  sunken: "#F4F5F7",
  raised: "#FFFFFF",
  overlay: "#FFFFFF",
} as const;

/** Semantic text colors. */
export const textColors = {
  default: "#172B4D",
  subtle: "#6B778C",
  subtlest: "#97A0AF",
  disabled: "#A5ADBA",
  inverse: "#FFFFFF",
  brand: "#0052CC",
  danger: "#DE350B",
  success: "#36B37E",
  warning: "#FFAB00",
} as const;

/** Border colors for cards, dividers, and inputs. */
export const borderColors = {
  default: "#DFE1E6",
  focused: "#4C9AFF",
  danger: "#DE350B",
} as const;

/** Brand and accent colors. */
export const brandColors = {
  primary: "#0052CC",
  primaryHovered: "#0065FF",
  primaryPressed: "#0747A6",
} as const;

/** Derived type for any color token value in the system. */
export type ColorToken =
  | (typeof scoreColors)[keyof typeof scoreColors]
  | (typeof surfaceColors)[keyof typeof surfaceColors]
  | (typeof textColors)[keyof typeof textColors]
  | (typeof borderColors)[keyof typeof borderColors]
  | (typeof brandColors)[keyof typeof brandColors];
