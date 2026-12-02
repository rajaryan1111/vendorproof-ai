import { useState } from "react";
import { apiBase } from "./api";

type Props = { path: string; digest: string; page?: number; label: string };

export function CitedSpan({ path, digest, page, label }: Props) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function inspect() {
    setBusy(true);
    setMessage("Loading source…");
    try {
      const response = await fetch(apiBase + path, {
        credentials: "include",
        cache: "no-store",
        headers: { "X-VP-Request": "1" },
      });
      if (!response.ok) throw Error();
      const ref = await response.json();
      if (
        ref.digest !== digest ||
        ref.page !== page ||
        typeof ref.excerpt !== "string" ||
        !["native", "ocr"].includes(ref.method)
      )
        throw Error();
      const bounds =
        Array.isArray(ref.bbox) &&
        ref.bbox.length === 4 &&
        ref.bbox.every(Number.isFinite)
          ? " · bounds " + ref.bbox.map((n: number) => n.toFixed(1)).join(", ")
          : "";
      setMessage(
        "Page " + page + " · " + ref.method + " · " + ref.excerpt + bounds,
      );
    } catch {
      setMessage("Source unavailable. Refresh the record to check access.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button type="button" disabled={busy} onClick={() => void inspect()}>
        {label}
      </button>
      {message && <span role="status">{message}</span>}
    </>
  );
}
