import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { CitedSpan } from "./CitedSpan";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it.each([
  { digest: "other", page: 2 },
  { digest: "expected", page: 1 },
])(
  "rejects a source whose version or page differs from the finding",
  async (identity) => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        Response.json({
          ...identity,
          method: "native",
          excerpt: "unrelated text",
          bbox: null,
        }),
      ),
    );
    render(
      <CitedSpan
        path="/sources/1"
        page={2}
        digest="expected"
        label="Open cited span"
      />,
    );
    fireEvent.click(screen.getByRole("button"));
    await screen.findByText(/Source unavailable/);
    expect(screen.queryByText(/unrelated text/)).toBeNull();
  },
);
