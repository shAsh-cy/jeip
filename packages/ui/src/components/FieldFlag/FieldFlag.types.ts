import React from "react";

export interface FieldFlagProps {
  /** The name of the ticket field containing the failure, e.g. "description" */
  field: string;
  /** Severity level: HIGH (red), MEDIUM (amber), LOW (grey/blue) */
  severity: "HIGH" | "MEDIUM" | "LOW";
  /** Instructional failure message */
  message: string;
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}
