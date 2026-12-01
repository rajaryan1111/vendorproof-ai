import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { fireEvent, waitFor } from "@testing-library/react";
import page from "../coverage.html?raw";

beforeEach(async () => {
  document.body.innerHTML = new DOMParser().parseFromString(
    page,
    "text/html",
  ).body.innerHTML;
  vi.resetModules();
  await import("./coverage");
});
afterEach(() => {
  vi.unstubAllGlobals();
  document.body.replaceChildren();
});

function submit() {
  fireEvent.click(document.querySelector("#sample")!);
  fireEvent.submit(document.querySelector("form")!);
}

it("sends only the four chosen dates and renders the server result", async () => {
  const fetch = vi.fn().mockResolvedValue(
    Response.json({
      title: "Coverage gap",
      message: "Three days outside the policy.",
      gap_days: 3,
    }),
  );
  vi.stubGlobal("fetch", fetch);
  submit();
  await waitFor(() =>
    expect(document.querySelector("#feedback h2")?.textContent).toBe(
      "Coverage gap",
    ),
  );
  const [url, options] = fetch.mock.calls[0];
  expect(new URL(url, "http://localhost").searchParams.size).toBe(4);
  expect(options.credentials).toBe("omit");
  expect(options.cache).toBe("no-store");
});

it("keeps inputs on a server error and removes stale findings after an edit", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(null, { status: 503 })),
  );
  submit();
  await waitFor(() =>
    expect(document.querySelector("#feedback")?.textContent).toContain(
      "did not return a result",
    ),
  );
  const input = document.querySelector<HTMLInputElement>('[name="work_end"]')!;
  expect(input.value).toBe("2027-05-03");
  fireEvent.input(input);
  expect(document.querySelector("#feedback")?.textContent).toBe("");
});

it("does not display results from a superseded request", async () => {
  let finish!: (r: Response) => void;
  vi.stubGlobal(
    "fetch",
    vi.fn().mockReturnValue(
      new Promise<Response>((r) => {
        finish = r;
      }),
    ),
  );
  submit();
  fireEvent.input(document.querySelector('[name="work_start"]')!);
  finish(
    Response.json({ title: "Stale result", message: "stale", gap_days: 0 }),
  );
  await new Promise((r) => setTimeout(r, 0));
  expect(document.querySelector("#feedback")?.textContent).toBe("");
});

it("preserves entered dates when the service asks the visitor to retry", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(null, { status: 429 })),
  );
  submit();
  await waitFor(() =>
    expect(document.querySelector("#feedback")?.textContent).toContain(
      "desk is busy",
    ),
  );
  expect(
    document.querySelector<HTMLInputElement>('[name="policy_end"]')?.value,
  ).toBe("2027-04-30");
});
