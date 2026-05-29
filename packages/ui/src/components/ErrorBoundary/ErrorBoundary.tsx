import React, { Component, ErrorInfo, ReactNode } from "react";
import { textColors, borderColors, surfaceColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";

export interface ErrorBoundaryProps {
  children: ReactNode;
  /** Custom fallback component or a render function receiving the error */
  fallback?: ReactNode | ((error: Error, errorInfo: ErrorInfo) => ReactNode);
  /** Optional callback fired when an error is caught */
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
}

export interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

/**
 * ErrorBoundary catches runtime exceptions in its child component tree.
 * Prevents cascading app failure and presents a beautiful Atlassian-styled recovery block.
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null,
    };
  }

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    this.setState({ errorInfo });
    if (this.props.onError) {
      this.props.onError(error, errorInfo);
    } else {
      console.error("[JEIP ErrorBoundary] Uncaught runtime exception:", error, errorInfo);
    }
  }

  render(): ReactNode {
    if (this.state.hasError) {
      const { error, errorInfo } = this.state;
      const { fallback } = this.props;

      if (fallback) {
        if (typeof fallback === "function" && error && errorInfo) {
          return (fallback as Function)(error, errorInfo);
        }
        return fallback as ReactNode;
      }

      // Default high-fidelity, defensible fallback UI:
      return (
        <div
          role="alert"
          style={{
            fontFamily: fontFamily.sans,
            backgroundColor: "#FFEBEB",
            border: `1px solid ${borderColors.danger}`,
            borderRadius: "4px",
            padding: spacing.md,
            margin: `${spacing.md} 0`,
          }}
        >
          <h3
            style={{
              margin: 0,
              fontSize: fontSize.md,
              fontWeight: fontWeight.bold,
              color: textColors.danger,
              display: "flex",
              alignItems: "center",
              gap: spacing.xs,
            }}
          >
            ⚠️ Component Render Failure
          </h3>
          <p
            style={{
              margin: `${spacing.xs} 0 0 0`,
              fontSize: fontSize.sm,
              color: textColors.default,
            }}
          >
            {error ? error.message : "An unexpected error occurred in the user interface."}
          </p>
          {errorInfo && (
            <details
              style={{
                marginTop: spacing.sm,
                fontSize: fontSize.xs,
                color: textColors.subtle,
                cursor: "pointer",
              }}
            >
              <summary style={{ fontWeight: fontWeight.medium }}>
                Show technical stack trace
              </summary>
              <pre
                style={{
                  fontFamily: fontFamily.mono,
                  backgroundColor: surfaceColors.default,
                  border: `1px solid ${borderColors.default}`,
                  padding: spacing.xs,
                  borderRadius: "3px",
                  overflowX: "auto",
                  marginTop: spacing.xs,
                  whiteSpace: "pre-wrap",
                  color: textColors.subtle,
                  textAlign: "left",
                }}
              >
                {errorInfo.componentStack}
              </pre>
            </details>
          )}
        </div>
      );
    }

    return this.props.children;
  }
}
