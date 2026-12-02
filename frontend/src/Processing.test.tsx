import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { Evidence, Processing } from "./Processing";

it("renders page references and untrusted candidate text literally", () => {
  const source = {
    page: 1,
    segment: 0,
    start: 0,
    end: 8,
    original: "<script>",
    method: "native",
  };
  const { container } = render(
    <Evidence
      report={{
        document_id: "version",
        version_digest: "digest",
        schema_version: "fields/1",
        implementation: "local/1",
        classification: {
          category: "insurance",
          status: "suggested",
          evidence: [source],
        },
        pages: [{ number: 1, warning: "sparse_text", segments: [], words: 1 }],
        candidates: [
          {
            key: "policyholder",
            value: "<script>",
            normalized: "<script>",
            status: "candidate",
            source,
          },
        ],
      }}
    />,
  );
  expect(screen.getByText(/Page 1, segment 1/)).toBeTruthy();
  expect(screen.getByText(/sparse text/)).toBeTruthy();
  expect(container.querySelector("script")).toBeNull();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("ends the loading state on failure and can recover on refresh", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockRejectedValueOnce(Error("offline"))
      .mockResolvedValueOnce(Response.json([])),
  );
  render(
    <Processing path="/test" editable restricted={false} reviewer={false} />,
  );
  await screen.findByRole("alert");
  expect(screen.getByRole("status").textContent).toContain("Unavailable");
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await screen.findByRole("button", { name: "Process PDF" });
});

it("removes the previous extraction when the newly requested attempt fails", async () => {
  const attempts = [2, 1].map((n) => ({
    id: String(n),
    attempt: n,
    state: "needs_review",
    category: null,
  }));
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(Response.json(attempts))
      .mockResolvedValueOnce(
        Response.json({
          fields: [{ key: "account_holder", status: "candidate", pages: [1] }],
          pages: [],
        }),
      )
      .mockResolvedValueOnce(new Response(null, { status: 503 })),
  );
  render(<Processing path="/test" editable={false} restricted reviewer />);
  fireEvent.click(
    await screen.findByRole("button", { name: "View extraction 1" }),
  );
  await screen.findByRole("heading", { name: "Review details" });
  fireEvent.click(screen.getByRole("button", { name: "View extraction 2" }));
  await screen.findByRole("alert");
  expect(screen.queryByRole("heading", { name: "Review details" })).toBeNull();
});
