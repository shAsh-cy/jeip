// Core tokens, hooks, and utils exports
export * from "./tokens/colors";
export * from "./tokens/spacing";
export * from "./tokens/typography";
export * from "./utils/formatScore";
export * from "./utils/classifyScore";
export * from "./utils/injectStyles";
export * from "./hooks/useDebounce";

// Component barrel exports
export * from "./components/LoadingSkeleton";
export * from "./components/ErrorBoundary";
export * from "./components/ScoreBadge";
export * from "./components/ScoreRing";
export * from "./components/FieldFlag";
export * from "./components/SuggestionCard";
export * from "./components/DuplicateCard";
export * from "./components/MetricTile";
export * from "./components/TrendChart";
export * from "./components/FailureList";

// Component type-only exports
export type { LoadingSkeletonProps } from "./components/LoadingSkeleton/LoadingSkeleton.types";
export type { ErrorBoundaryProps, ErrorBoundaryState } from "./components/ErrorBoundary/ErrorBoundary.types";
export type { ScoreBadgeProps } from "./components/ScoreBadge/ScoreBadge.types";
export type { ScoreRingProps } from "./components/ScoreRing/ScoreRing.types";
export type { FieldFlagProps } from "./components/FieldFlag/FieldFlag.types";
export type { SuggestionCardProps, AISuggestion } from "./components/SuggestionCard/SuggestionCard.types";
export type { DuplicateCardProps, DuplicateMatch, DuplicateResult } from "./components/DuplicateCard/DuplicateCard.types";
export type { MetricTileProps } from "./components/MetricTile/MetricTile.types";
export type { TrendChartProps, WeeklyTrendPoint } from "./components/TrendChart/TrendChart.types";
export type { FailureListProps, CommonFailure } from "./components/FailureList/FailureList.types";
