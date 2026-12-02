import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { apiBase } from "./api";
import { CitedName } from "./CitedName";
import { EvidenceTrail } from "./EvidenceTrail";
import packet from "./demoPacket.json";

export const letters: Record<string, string> = {
  original: "Original letter",
  scan: "Scanned copy",
  corrected: "Corrected letter",
  pending: "Incomplete letter",
};
const calls = [
  { id: "conflict", label: "Flag a mismatch", result: "The names differ" },
  {
    id: "insufficient",
    label: "Inspect the scan",
    result: "Inspect the original scan",
  },
  { id: "exact_match", label: "Names agree", result: "The names match" },
];
type Citation = (typeof packet.cases)[number]["citations"][number];
const pdfPath = (ref: Citation) => "/demo/packet/" + ref.file + ".pdf";

function Fingerprints({ citations }: { citations: Citation[] }) {
  const [status, setStatus] = useState("");
  const checking = status === "Checking both PDFs…";
  async function check() {
    setStatus("Checking both PDFs…");
    try {
      const matches = await Promise.all(
        citations.map(async (ref) => {
          const response = await fetch(pdfPath(ref), {
            credentials: "omit",
            cache: "no-store",
          });
          if (!response.ok) throw Error("PDF unavailable");
          const hash = await crypto.subtle.digest(
            "SHA-256",
            await response.arrayBuffer(),
          );
          const hex = Array.from(new Uint8Array(hash), (b) =>
            b.toString(16).padStart(2, "0"),
          ).join("");
          return hex === ref.sha256;
        }),
      );
      setStatus(
        matches.every(Boolean)
          ? "Both PDFs match the files used in the recorded run."
          : "File mismatch. The recorded finding cannot be linked to both downloaded PDFs.",
      );
    } catch {
      setStatus(
        "Could not check both PDFs. Try again when the files are available.",
      );
    }
  }
  return (
    <div className="fingerprints">
      <button type="button" disabled={checking} onClick={() => void check()}>
        Check PDF fingerprints
      </button>
      <span role="status">{status}</span>
    </div>
  );
}

export function ReviewDesk({ letter }: { letter: string | null }) {
  const current =
    packet.cases.find((row) => row.id === letter) ?? packet.cases[0];
  return (
    <div className="review-desk">
      <div className="desk-intro">
        <p className="desk-kicker">Accounts payable / Supplier onboarding</p>
        <h1>Before the first payment</h1>
        <p>
          Orchid Metal Works has sent its bank details. Does the account belong
          to the same company on paper? Make the call, then compare it with
          VendorProof.
        </p>
      </div>
      <nav className="letter-tabs" aria-label="Bank letter edition">
        {packet.cases.map((row) => (
          <Link
            key={row.id}
            to={"?letter=" + row.id}
            aria-current={row.id === current.id ? "page" : undefined}
          >
            {letters[row.id]}
          </Link>
        ))}
      </nav>
      <CaseReview key={current.id} current={current} />
    </div>
  );
}

export function LiveReview({ current }: { current: (typeof packet.cases)[number] }) {
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [verifiedVersion, setVerifiedVersion] = useState("");
  const active = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      active.current?.abort();
      active.current = null;
    },
    [],
  );
  async function run() {
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    setVerifiedVersion("");
    setStatus(
      "Contacting the verification service. It may take a moment to wake up.",
    );
    const timeout = setTimeout(() => controller.abort(), 90000);
    try {
      const response = await fetch(apiBase + "/public/review/" + current.id, {
        credentials: "omit",
        cache: "no-store",
        signal: controller.signal,
      });
      if (response.status === 429) {
        if (active.current === controller)
          setStatus(
            "The public desk is busy. Wait a moment and run the check again.",
          );
        return;
      }
      if (!response.ok) throw Error("unavailable");
      const data = await response.json();
      if (active.current !== controller) return;
      const matches =
        data.edition === current.id &&
        typeof data.version === "string" &&
        data.outcome === current.outcome &&
        data.explanation === current.explanation &&
        Array.isArray(data.citations) &&
        data.citations.length === current.citations.length &&
        current.citations.every((ref, i) => {
          const entry = data.citations[i];
          return (
            entry?.digest === ref.sha256 &&
            entry?.page === ref.page &&
            entry?.value === ref.value
          );
        });
      if (matches) setVerifiedVersion(data.version);
      setStatus(
        matches
          ? "Live result: " +
              data.explanation +
              " Both citations match this file pair." +
              (data.version === packet.version
                ? ""
                : " Live rules " +
                  data.version +
                  " · recorded rules " +
                  packet.version +
                  ".")
          : "The live result differs from the recorded case. Check both source PDFs before using either finding.",
      );
    } catch {
      if (active.current === controller)
        setStatus(
          "Live verification unavailable. The recorded finding is shown above. You can retry.",
        );
    } finally {
      clearTimeout(timeout);
      if (active.current === controller) {
        active.current = null;
        setBusy(false);
      }
    }
  }
  return (
    <div className="live-review">
      <button type="button" disabled={busy} onClick={() => void run()}>
        Run live verification
      </button>
      <p role="status">{status}</p>
      {verifiedVersion && (
        <a
          download={"vendorproof-" + current.id + ".txt"}
          href={
            "data:text/plain;charset=utf-8," +
            encodeURIComponent(
              [
                "VendorProof AI | Fictional supplier review",
                letters[current.id] + " | " + verifiedVersion,
                current.explanation,
                "",
                ...current.citations.map(
                  (ref) =>
                    ref.file +
                    ".pdf · page " +
                    ref.page +
                    " · " +
                    ref.method +
                    "\n" +
                    ref.before +
                    ref.value +
                    ref.after +
                    "\nSHA-256 " +
                    ref.sha256,
                ),
                "",
                "Reviewer follow-up",
                current.action,
                "",
                "This comparison covers supplied names only. Bank ownership and issuer authenticity require independent confirmation.",
              ].join("\n"),
            )
          }
        >
          Download evidence note
        </a>
      )}
    </div>
  );
}

function CaseReview({ current }: { current: (typeof packet.cases)[number] }) {
  const [choice, setChoice] = useState("");
  const caseCalls =
    current.id === "pending"
      ? calls.map((call) =>
          call.id === "insufficient"
            ? {
                ...call,
                label: "Request the missing name",
                result: "Account holder unconfirmed",
              }
            : call,
        )
      : calls;
  const result = caseCalls.find((call) => call.id === current.outcome);
  return (
    <>
      <div className="case-evidence">
        {current.citations.map((ref, i) => {
          const title =
            i === 0 ? "Company registration" : "Bank verification letter";
          return (
            <article className="source-sheet" key={ref.file}>
              <div className="folio">
                <span>Exhibit {i === 0 ? "A" : "B"}</span>
                <span>Page {ref.page}</span>
              </div>
              <h2>{title}</h2>
              <blockquote>
                <span>{ref.before.trim()}</span>
                <strong>
                  <CitedName
                    value={ref.value}
                    other={choice ? current.citations[1 - i].value : undefined}
                  />
                </strong>
                {ref.after}
              </blockquote>
              <div className="sheet-bottom">
                <small>
                  {ref.method === "ocr" ? "Read by OCR" : "Selectable PDF text"}
                </small>
                <a
                  href={pdfPath(ref)}
                  target="_blank"
                  rel="noreferrer"
                  aria-label={"Open " + title + " PDF in a new tab"}
                >
                  Open PDF ↗
                </a>
              </div>
            </article>
          );
        })}
      </div>
      <section className="desk-decision" aria-labelledby="review-question">
        <h2 id="review-question">What would you record?</h2>
        <div className="desk-choices">
          {caseCalls.map((call) => (
            <button
              type="button"
              key={call.id}
              aria-pressed={choice === call.label}
              onClick={() => setChoice(call.label)}
            >
              {call.label}
            </button>
          ))}
        </div>
        <div aria-live="polite">
          {choice && (
            <div className="desk-result">
              <p className="desk-kicker">Recorded finding</p>
              <h3>{result?.result ?? current.outcome}</h3>
              <p>{current.explanation}</p>
              <p>
                <strong>Next step</strong> · {current.action}
              </p>
              <small>Your call: {choice}</small>
              <LiveReview current={current} />
            </div>
          )}
        </div>
      </section>
      <EvidenceTrail demo={packet.trails} letter={current.id} />
      <details className="desk-proof">
        <summary>How this finding was produced</summary>
        <p>
          Each letter was paired with the same registration PDF and processed
          locally. This desk replays the saved <code>{packet.version}</code>{" "}
          finding. Run live verification to extract and compare the fields again
          on the server using the fixed page transcripts. OCR was performed
          locally on the scanned copy.
        </p>
        <p>
          A fingerprint check downloads the two public PDFs and compares their
          SHA-256 hashes with the recorded inputs.
        </p>
        <Fingerprints citations={current.citations} />
      </details>
    </>
  );
}
