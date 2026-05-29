import React from "react";
import { render, act } from "@testing-library/react";
import "@testing-library/jest-dom";
import { useTicketScoring } from "../hooks/useTicketScoring";
import { JEIPApiClient } from "../api/client";

// Polyfill Web Crypto API in Jest JSDOM and Node global context
const nodeCrypto = require("crypto");
const cryptoMock = {
  subtle: {
    digest: async (algorithm: string, data: Uint8Array): Promise<ArrayBuffer> => {
      const hashName = algorithm.toLowerCase().replace("-", "");
      const hash = nodeCrypto.createHash(hashName).update(Buffer.from(data)).digest();
      return hash.buffer.slice(hash.byteOffset, hash.byteOffset + hash.byteLength);
    },
  },
};

// Force JSDOM to overwrite its default read-only window.crypto with our fully-featured mock
Object.defineProperty(global, "crypto", {
  value: cryptoMock,
  configurable: true,
  writable: true,
});

if (typeof window !== "undefined") {
  Object.defineProperty(window, "crypto", {
    value: cryptoMock,
    configurable: true,
    writable: true,
  });
}

// Polyfill TextEncoder and TextDecoder in Jest JSDOM Node environment
if (typeof global.TextEncoder === "undefined") {
  const { TextEncoder, TextDecoder } = require("util");
  global.TextEncoder = TextEncoder;
  global.TextDecoder = TextDecoder;
}

// Mock Atlassian Forge bridge & react modules standard interfaces
jest.mock("@forge/bridge", () => ({
  view: { getContext: jest.fn() },
  requestJira: jest.fn(),
}), { virtual: true });

jest.mock("@forge/react", () => ({
  useProductContext: jest.fn(),
}), { virtual: true });

describe("useTicketScoring Hook Debounce and Caching Rules", () => {
  let apiClient: JEIPApiClient;

  beforeEach(() => {
    jest.useFakeTimers();
    apiClient = new JEIPApiClient("http://localhost:8000");
    apiClient.scoreTicket = jest.fn().mockResolvedValue({
      ticket_id: "PROJ-101",
      total_score: 85,
      sub_scores: { completeness: 90 },
      rule_flags: [],
      cache_hit: false,
    });
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  // Test component wrapper to cleanly run and read hooks in render lifecycles
  const TestComponent = ({
    ticketFields,
    onState,
  }: {
    ticketFields: any;
    onState: (state: any) => void;
  }) => {
    const state = useTicketScoring({
      ticketId: "PROJ-101",
      projectKey: "PROJ",
      issueType: "STORY",
      ticketFields,
      apiClient,
    });
    
    // Pass the active hook state back to test assertions
    React.useEffect(() => {
      onState(state);
    }, [state]);

    return <div />;
  };

  it("respects debounce delay before initiating a subsequent API score check", async () => {
    const fields = { summary: "Initial summary" };
    let latestState: any = null;

    // Use async act to wrap rendering and flush initial mount state updates
    let utils: any;
    await act(async () => {
      utils = render(
        <TestComponent
          ticketFields={fields}
          onState={(s) => {
            latestState = s;
          }}
        />
      );
    });

    const { rerender } = utils;

    // Flush initial hashing microtasks
    await act(async () => {
      await Promise.resolve();
    });

    // Score evaluation triggers immediately on mount to provide instant feedback
    expect(apiClient.scoreTicket).toHaveBeenCalledTimes(1);

    // Edit fields (simulates typing)
    await act(async () => {
      rerender(
        <TestComponent
          ticketFields={{ summary: "Typing changes..." }}
          onState={(s) => {
            latestState = s;
          }}
        />
      );
    });

    // Typings should not trigger a second API call immediately
    expect(apiClient.scoreTicket).toHaveBeenCalledTimes(1);

    // Advance timers by less than the debounce duration (2000ms)
    act(() => {
      jest.advanceTimersByTime(1000);
    });
    expect(apiClient.scoreTicket).toHaveBeenCalledTimes(1);

    // Advance timers past the full debounce threshold
    await act(async () => {
      jest.advanceTimersByTime(1100);
    });

    // Flush hash compilation promise resolves
    await act(async () => {
      await Promise.resolve();
    });

    // The second API call is successfully debounced and fired
    expect(apiClient.scoreTicket).toHaveBeenCalledTimes(2);
  });

  it("does not fire scoring requests again on unchanged content_hash / fields", async () => {
    const fields = { summary: "Steady summary" };
    let latestState: any = null;

    let utils: any;
    await act(async () => {
      utils = render(
        <TestComponent
          ticketFields={fields}
          onState={(s) => {
            latestState = s;
          }}
        />
      );
    });

    const { rerender } = utils;

    // Trigger initial mount hashing completion
    await act(async () => {
      await Promise.resolve();
    });

    expect(apiClient.scoreTicket).toHaveBeenCalledTimes(1);

    // Rerender with identical field value contents
    await act(async () => {
      rerender(
        <TestComponent
          ticketFields={{ summary: "Steady summary" }}
          onState={(s) => {
            latestState = s;
          }}
        />
      );
    });

    // Advance timer past debounce threshold
    await act(async () => {
      jest.advanceTimersByTime(2100);
    });
    await act(async () => {
      await Promise.resolve();
    });

    // API should not have been called a second time because the content hash remained identical
    expect(apiClient.scoreTicket).toHaveBeenCalledTimes(1);
  });
});
