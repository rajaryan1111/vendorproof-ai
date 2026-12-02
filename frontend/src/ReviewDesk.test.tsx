import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { PublicDemo } from "./PublicDemo";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function open(path = "/demo") {
  render(
    <MemoryRouter initialEntries={[path]}>
      <PublicDemo />
    </MemoryRouter>,
  );
}

it("lets a reviewer compare their call against the cited run and change the evidence", () => {
  open();
  expect(screen.queryByText("Recorded finding")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Flag a mismatch" }));
  expect(screen.getByText("The names differ")).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Scanned copy" }));
  expect(screen.queryByText("Recorded finding")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Flag a mismatch" }));
  expect(screen.getByText("Inspect the original scan")).toBeTruthy();
  expect(screen.getByText(/Your call: Flag a mismatch/)).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Corrected letter" }));
  fireEvent.click(screen.getByRole("button", { name: "Names agree" }));
  expect(screen.getByText("The names match")).toBeTruthy();
});

it("reports an unavailable source when a fingerprint check fails", async () => {
  const fetch = vi.fn().mockRejectedValue(Error("offline"));
  vi.stubGlobal("fetch", fetch);
  open("/demo?letter=scan");
  fireEvent.click(
    screen.getByRole("button", { name: "Check PDF fingerprints" }),
  );
  await screen.findByText(/Could not check both PDFs/);
  expect(fetch).toHaveBeenCalledWith("/demo/packet/scan.pdf", {
    credentials: "omit",
    cache: "no-store",
  });
});

it("preserves shared links and validates files in the interactive tour", async () => {
  open("/demo?case=alias");
  expect(screen.getByText("Normalized match")).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Local walkthrough" }));
  expect(
    screen.getByRole("heading", { name: "Supplier dashboard" }),
  ).toBeTruthy();
  expect(screen.queryByRole("img")).toBeNull();
  fireEvent.click(screen.getByRole("link", { name: "2. Upload a PDF" }));
  fireEvent.change(screen.getByLabelText("Choose a sample PDF"), {
    target: {
      files: [new File(["text"], "wrong.txt", { type: "text/plain" })],
    },
  });
  expect((await screen.findByRole("alert")).textContent).toMatch(/PDF/);
});

it("keeps the recorded result available if the live verification service is down", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(null, { status: 503 }));
  vi.stubGlobal("fetch", fetch);
  open("/demo?letter=pending");
  fireEvent.click(
    screen.getByRole("button", { name: "Request the missing name" }),
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Run live verification" }),
  );
  await screen.findByText(/Live verification unavailable/);
  expect(screen.getByText("Account holder unconfirmed")).toBeTruthy();
  expect(fetch).toHaveBeenCalledWith(
    expect.stringMatching(/\/public\/review\/pending$/),
    expect.objectContaining({ credentials: "omit", cache: "no-store" }),
  );
});

it("exports a cited handoff only after both live sources agree", async () => {
  const packet = (await import("./demoPacket.json")).default;
  const row = packet.cases[0];
  const live = {
    edition: row.id,
    version: "verify/2",
    outcome: row.outcome,
    explanation: row.explanation,
    citations: row.citations.map((r) => ({
      digest: r.sha256,
      page: r.page,
      value: r.value,
    })),
  };
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json(live))
    .mockResolvedValueOnce(Response.json({ ...live, citations: [] }));
  vi.stubGlobal("fetch", fetch);
  open();
  fireEvent.click(screen.getByRole("button", { name: "Flag a mismatch" }));
  const button = screen.getByRole("button", { name: "Run live verification" });
  fireEvent.click(button);
  const link = await screen.findByRole("link", {
    name: "Download evidence note",
  });
  expect(decodeURIComponent(link.getAttribute("href")!)).toContain(
    row.citations[0].sha256,
  );
  expect(screen.getByText(/Live rules verify\/2/)).toBeTruthy();
  fireEvent.click(button);
  await screen.findByText(/differs from the recorded case/);
  expect(
    screen.queryByRole("link", { name: "Download evidence note" }),
  ).toBeNull();
});

it("keeps the public finding visible during a rate-limited live check", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(null, { status: 429 })),
  );
  open();
  fireEvent.click(screen.getByRole("button", { name: "Flag a mismatch" }));
  fireEvent.click(
    screen.getByRole("button", { name: "Run live verification" }),
  );
  await screen.findByText(/The public desk is busy/);
  expect(screen.getByText("The names differ")).toBeTruthy();
  expect(
    screen.queryByRole("link", { name: "Download evidence note" }),
  ).toBeNull();
});

it("keeps a missing sample out of the walkthrough and offers a retry", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(null, { status: 503 })),
  );
  open("/demo?step=upload");
  fireEvent.click(screen.getByRole("button", { name: "Use sample PDF" }));
  expect((await screen.findByRole("alert")).textContent).toMatch(
    /could not be loaded/,
  );
  fireEvent.click(screen.getByRole("link", { name: "4. Review findings" }));
  expect(
    screen.getByRole("link", { name: "Attach a sample bank letter" }),
  ).toBeTruthy();
  expect(
    screen.queryByRole("button", { name: "Run live verification" }),
  ).toBeNull();
});
