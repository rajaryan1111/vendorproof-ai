import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { EvidenceTrail } from "./EvidenceTrail";
import packet from "./demoPacket.json";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function toggle() {
  fireEvent.click(screen.getByRole("button", { name: "Find source passages" }));
}

it("retrieves fictional exhibit passages by topic without calling an API", () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  render(<EvidenceTrail demo={packet.trails} letter="scan" />);
  toggle();
  expect(screen.getByText("Legal name", { selector: "mark" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Bank details" }));
  expect(screen.getByText("Account holder", { selector: "mark" })).toBeTruthy();
  expect(
    screen.getAllByRole("link", { name: /scan.pdf/ })[0].getAttribute("href"),
  ).toBe("/demo/packet/scan.pdf#page=1");
  fireEvent.click(screen.getByRole("button", { name: "Coverage dates" }));
  expect(
    screen.getAllByText("No matching label in the extracted text."),
  ).toHaveLength(2);
  expect(fetch).not.toHaveBeenCalled();
});

it("loads private results on demand and keeps unavailable documents visible", async () => {
  const doc = {
    ...packet.trails.registration.identity,
    id: "doc1",
    matches: 7,
    pages: 8,
  };
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ documents: [doc], next: "cursor" }))
    .mockResolvedValueOnce(
      Response.json({
        documents: [
          {
            id: "doc2",
            filename: "pending.pdf",
            pages: 0,
            matches: 0,
            passages: [],
          },
        ],
        next: null,
      }),
    );
  vi.stubGlobal("fetch", fetch);
  render(<EvidenceTrail supplierId="supplier1" />);
  expect(fetch).not.toHaveBeenCalled();
  toggle();
  const source = await screen.findByRole("link", {
    name: /Download registration.pdf/,
  });
  expect(source.getAttribute("href")).toMatch(
    /\/suppliers\/supplier1\/documents\/doc1#page=1$/,
  );
  expect(screen.getByText(/Showing 1 of 7/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Next documents" }));
  await screen.findByText("Latest extraction unavailable.");
  expect(fetch.mock.calls[1][0]).toContain("topic=identity&after=cursor");
  expect(fetch.mock.calls[0][1]).toMatchObject({
    credentials: "include",
    cache: "no-store",
  });
  expect(screen.queryByText("Legal name", { selector: "mark" })).toBeNull();
});

it("cancels superseded requests, reports errors and retries", async () => {
  let finish!: (value: Response) => void;
  const fetch = vi
    .fn()
    .mockImplementationOnce(
      () =>
        new Promise<Response>((resolve) => {
          finish = resolve;
        }),
    )
    .mockResolvedValueOnce(new Response("", { status: 403 }))
    .mockResolvedValueOnce(Response.json({ documents: [], next: null }));
  vi.stubGlobal("fetch", fetch);
  render(<EvidenceTrail supplierId="supplier1" />);
  toggle();
  fireEvent.click(screen.getByRole("button", { name: "Bank details" }));
  await screen.findByRole("alert");
  expect(fetch.mock.calls[0][1].signal.aborted).toBe(true);
  finish(
    Response.json({
      documents: [packet.trails.registration.identity],
      next: null,
    }),
  );
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await screen.findByText("No active documents in this batch.");
  await waitFor(() =>
    expect(screen.queryByText("registration.pdf")).toBeNull(),
  );
});

it("keeps nearby OCR text separate from the matched label", async () => {
  const passage = {
    page: 2,
    segment: 3,
    start: 0,
    end: 8,
    method: "ocr",
    before: "",
    match: "Payee",
    after: ":",
    clipped: false,
    next_line: { segment: 4, text: "<script>Sample Bank</script>" },
  };
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      Response.json({
        documents: [
          {
            id: "doc2",
            filename: "scan.pdf",
            pages: 3,
            matches: 1,
            passages: [passage],
          },
        ],
        next: null,
      }),
    ),
  );
  const { container } = render(<EvidenceTrail supplierId="supplier2" />);
  toggle();
  await screen.findByText("Next OCR line");
  expect(screen.getByText("Payee", { selector: "mark" })).toBeTruthy();
  expect(
    screen.getByText("<script>Sample Bank</script>", { selector: "p" }),
  ).toBeTruthy();
  expect(container.querySelector("script")).toBeNull();
});
