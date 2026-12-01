import { useState } from "react";
import { Link } from "react-router-dom";
import { CitedName } from "./CitedName";
import { EvidenceTrail } from "./EvidenceTrail";
import packet from "./demoPacket.json";

const letters: Record<string, string> = {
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
          finding. The scanned letter is an image of the original letter.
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
