import React from "react";

export interface CommonFailure {
  /** The name of the ticket field containing the failure (e.g. "description") */
  field_name: string;
  /** The category or code of the quality failure type */
  failure_type: string;
  /** Total count of recorded failure instances */
  count: number;
  /** The occurrence rate percentage of this failure across evaluated tickets */
  percentage: number;
}

export interface FailureListProps {
  /** Unfiltered list of frequent quality failures from project analytics */
  failures: CommonFailure[];
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}
