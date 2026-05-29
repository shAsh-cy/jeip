import React from "react";
import { render, screen, act } from "@testing-library/react";
import "@testing-library/jest-dom";
import { JEIPPanel } from "../index";
import { useTicketScoring } from "../hooks/useTicketScoring";
import { useDuplicateDetection } from "../hooks/useDuplicateDetection";

// Mock the hooks to orchestrate specific presentation scenarios
jest.mock("../hooks/useTicketScoring");
jest.mock("../hooks/useDuplicateDetection");

// Mock Atlassian Forge bridge & react modules standard interfaces
jest.mock("@forge/bridge", () => ({
  view: {
    getContext: jest.fn().mockResolvedValue({
      extension: {
        issue: { key: "PROJ-101", id: "10001", type: "STORY" },
        project: { key: "PROJ", id: "10000" },
      },
    }),
  },
  requestJira: jest.fn().mockResolvedValue({
    json: jest.fn().mockResolvedValue({
      fields: {
        summary: "Mock issue summary",
        description: "Mock issue description",
        priority: { name: "MEDIUM" },
      },
    }),
  }),
}), { virtual: true });

jest.mock("@forge/react", () => ({
  useProductContext: jest.fn().mockReturnValue({
    extension: {
      issue: { key: "PROJ-101", id: "10001", type: "STORY" },
      project: { key: "PROJ", id: "10000" },
    },
  }),
}), { virtual: true });

const mockUseTicketScoring = useTicketScoring as jest.Mock;
const mockUseDuplicateDetection = useDuplicateDetection as jest.Mock;

describe("JEIP Custom UI Panel Component Layouts", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders rule flags when scoreResult contains rule_flags", async () => {
    mockUseTicketScoring.mockReturnValue({
      scoreResult: {
        ticket_id: "PROJ-101",
        content_hash: "mock-hash",
        total_score: 55,
        sub_scores: {
          completeness: 80,
          clarity: 45,
          actionability: 50,
          reproducibility: 60,
          specificity: 40,
        },
        rule_flags: [
          { field: "description", severity: "HIGH", message: "Missing explicit reproduction steps." },
        ],
        ai_suggestions: [],
        overall_assessment: "Quality needs review",
        ai_error: null,
        cache_hit: false,
      },
      isLoading: false,
      error: null,
      contentHash: "mock-hash",
    });

    mockUseDuplicateDetection.mockReturnValue({
      duplicateResult: { duplicates: [] },
      isLoading: false,
    });

    await act(async () => {
      render(<JEIPPanel />);
    });

    // Assert that the Field checks section and the specified rule flag are rendered
    expect(screen.getByText("Field checks")).toBeInTheDocument();
    expect(screen.getByText("description")).toBeInTheDocument();
    expect(screen.getByText("HIGH Severity")).toBeInTheDocument();
    expect(screen.getByText("Missing explicit reproduction steps.")).toBeInTheDocument();
  });

  it("renders AI unavailable banner when ai_error is set", async () => {
    mockUseTicketScoring.mockReturnValue({
      scoreResult: {
        ticket_id: "PROJ-101",
        content_hash: "mock-hash",
        total_score: 70,
        sub_scores: { completeness: 90, clarity: null },
        rule_flags: [],
        ai_suggestions: null,
        ai_error: "Anthropic API limit reached",
        cache_hit: false,
      },
      isLoading: false,
      error: null,
      contentHash: "mock-hash",
    });

    mockUseDuplicateDetection.mockReturnValue({
      duplicateResult: { duplicates: [] },
      isLoading: false,
    });

    await act(async () => {
      render(<JEIPPanel />);
    });

    // Assert that the non-intrusive warning banner is rendered
    expect(screen.getByText("AI suggestions unavailable — showing field checks only")).toBeInTheDocument();
  });

  it("renders LoadingSkeleton components during loading states", async () => {
    mockUseTicketScoring.mockReturnValue({
      scoreResult: null,
      isLoading: true,
      error: null,
      contentHash: "",
    });

    mockUseDuplicateDetection.mockReturnValue({
      duplicateResult: null,
      isLoading: true,
    });

    let container: HTMLElement | undefined;
    await act(async () => {
      const utils = render(<JEIPPanel />);
      container = utils.container;
    });

    // Assert that standard shimmer bones are visible in the suggestion section and duplicate section
    const skeletonElements = container!.querySelectorAll('[role="progressbar"]');
    expect(skeletonElements.length).toBeGreaterThan(0);
  });
});
