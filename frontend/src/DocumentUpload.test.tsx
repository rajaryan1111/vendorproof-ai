import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { DocumentUpload } from "./DocumentUpload";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("rejects multiple or oversized PDFs before transport", () => {
  render(
    <DocumentUpload
      supplierId="supplier"
      documents={[]}
      onStored={vi.fn()}
      onSignIn={vi.fn()}
    />,
  );
  const zone = screen.getByText("Drop a PDF here").parentElement!;
  const pdf = new File(["%PDF-1"], "policy.pdf", { type: "application/pdf" });
  fireEvent.drop(zone, { dataTransfer: { files: [pdf, pdf] } });
  expect(screen.getByRole("alert").textContent).toContain("one PDF");
  const large = new File([new Uint8Array(5 * 1024 * 1024 + 1)], "large.pdf");
  fireEvent.change(screen.getByLabelText("PDF document"), {
    target: { files: [large] },
  });
  expect(screen.getByRole("alert").textContent).toContain("5 MiB");
});

it("reports transfer separately from server acceptance and supports a manual retry", () => {
  const transport = {
    upload: {} as {
      onprogress: (event: {
        lengthComputable: boolean;
        loaded: number;
        total: number;
      }) => void;
    },
    open: vi.fn(),
    setRequestHeader: vi.fn(),
    send: vi.fn(),
    abort: vi.fn(),
    status: 503,
    response: null as unknown,
    onload: () => {},
  };
  vi.stubGlobal(
    "XMLHttpRequest",
    vi.fn(function () {
      return transport;
    }),
  );
  const stored = vi.fn();
  render(
    <DocumentUpload
      supplierId="supplier"
      documents={[]}
      onStored={stored}
      onSignIn={vi.fn()}
    />,
  );
  const file = new File(["%PDF-1"], "policy.pdf", { type: "application/pdf" });
  fireEvent.change(screen.getByLabelText("PDF document"), {
    target: { files: [file] },
  });
  fireEvent.click(screen.getByRole("button", { name: "Upload PDF" }));
  expect(transport.send).toHaveBeenCalledWith(file);
  act(() =>
    transport.upload.onprogress({
      lengthComputable: true,
      loaded: 6,
      total: 6,
    }),
  );
  expect(screen.getByRole("status").textContent).toContain(
    "Waiting for server",
  );
  expect(stored).not.toHaveBeenCalled();
  act(() => transport.onload());
  expect(screen.getByRole("alert").textContent).toMatch(
    /temporarily unavailable/i,
  );
  fireEvent.click(screen.getByRole("button", { name: "Retry upload" }));
  const firstUrl = new URL(transport.open.mock.calls[0][1], "http://localhost");
  expect(firstUrl.searchParams.get("upload_id")).toMatch(/^[a-f0-9-]{36}$/);
  expect(transport.open.mock.calls[1]).toEqual(transport.open.mock.calls[0]);
  transport.status = 201;
  transport.response = { id: "stored-id", status: "stored" };
  act(() => transport.onload());
  expect(stored).toHaveBeenCalledOnce();
  expect(screen.getByRole("status").textContent).toContain("PDF stored");
});
