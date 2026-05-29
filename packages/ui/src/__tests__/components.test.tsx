import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import { ScoreRing } from "../components/ScoreRing";
import { SuggestionCard, AISuggestion } from "../components/SuggestionCard";
import { DuplicateCard } from "../components/DuplicateCard";
import { FieldFlag } from "../components/FieldFlag";

describe("ScoreRing Component", () => {
  it("renders progress score correctly and shows pulsing dot when isPending is true", () => {
    // Render standard completed score
    const { rerender } = render(<ScoreRing score={75} />);
    expect(screen.getByText("75")).toBeInTheDocument();
    expect(screen.queryByTitle("AI analysis running in background")).not.toBeInTheDocument();

    // Rerender with isPending=true and check pulsing dot
    rerender(<ScoreRing score={42} isPending={true} />);
    expect(screen.getByText("42")).toBeInTheDocument();
    expect(screen.getByTitle("AI analysis running in background")).toBeInTheDocument();
  });
});

describe("SuggestionCard Component", () => {
  const mockSuggestion: AISuggestion = {
    field: "description",
    severity: "HIGH",
    confidence: "HIGH",
    issue: "Description is missing a technical stack description.",
    suggestion: "Provide concrete libraries and framework version listings.",
    rewrite: "This project is built using PostgreSQL 16 and Redis 7.",
  };

  it("starts collapsed and displays diff comparisons when expanded", () => {
    render(
      <SuggestionCard
        suggestion={mockSuggestion}
        originalValue="This is a simple database project."
      />
    );

    // Assert that detailed panels are hidden initially
    expect(screen.queryByText("ORIGINAL VALUE")).not.toBeInTheDocument();
    expect(screen.queryByText("AI PROPOSED REWRITE")).not.toBeInTheDocument();

    // Toggle open the accordion by clicking the header button
    const headerButton = screen.getByRole("button");
    fireEvent.click(headerButton);

    // Assert detailed sections are now visible after toggle
    expect(screen.getByText("ORIGINAL VALUE")).toBeInTheDocument();
    expect(screen.getByText("AI PROPOSED REWRITE")).toBeInTheDocument();
    expect(screen.getByText("This is a simple database project.")).toBeInTheDocument();
    expect(screen.getByText("This project is built using PostgreSQL 16 and Redis 7.")).toBeInTheDocument();
  });
});

describe("DuplicateCard Component", () => {
  it("renders a supportive empty state when no duplicates are detected", () => {
    render(<DuplicateCard duplicateResult={null} isLoading={false} />);
    
    expect(screen.getByText("No Duplicates Detected")).toBeInTheDocument();
    expect(screen.getByText(/No similar issues exist in this project/i)).toBeInTheDocument();
  });

  it("renders a loading skeleton when loading duplicates independently", () => {
    const { container } = render(<DuplicateCard duplicateResult={null} isLoading={true} />);
    
    // Renders progression bars
    const progressBars = container.querySelectorAll('[role="progressbar"]');
    expect(progressBars.length).toBeGreaterThan(0);
  });
});

describe("FieldFlag Component", () => {
  it("applies correct severity label and message text", () => {
    render(
      <FieldFlag
        field="description"
        severity="HIGH"
        message="A ticket description must contain at least 50 characters."
      />
    );

    // Verify presence of correct elements
    expect(screen.getByText("description")).toBeInTheDocument();
    expect(screen.getByText("HIGH Severity")).toBeInTheDocument();
    expect(screen.getByText("A ticket description must contain at least 50 characters.")).toBeInTheDocument();
  });
});
