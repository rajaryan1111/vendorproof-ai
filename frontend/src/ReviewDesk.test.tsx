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

it("preserves shared links to earlier examples and the local tour", () => {
  open("/demo?case=alias");
  expect(screen.getByText("Normalized match")).toBeTruthy();
  fireEvent.click(screen.getByRole("link", { name: "Local walkthrough" }));
  expect(screen.getByRole("img").getAttribute("src")).toBe(
    "/demo/dashboard.jpg",
  );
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
