import React, { ErrorInfo, ReactNode } from "react";

export interface ErrorBoundaryProps {
  /** The child components wrapped inside this error boundary */
  children: ReactNode;
  /** Custom fallback component or a render function receiving the error */
  fallback?: ReactNode | ((error: Error, errorInfo: ErrorInfo) => ReactNode);
  /** Optional callback fired when an error is caught */
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
}

export interface ErrorBoundaryState {
  /** Whether a component render error has been caught */
  hasError: boolean;
  /** The caught error instance */
  error: Error | null;
  /** Details about the stack trace and component hierarchy of the failure */
  errorInfo: ErrorInfo | null;
}
