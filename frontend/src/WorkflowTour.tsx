import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import packet from "./demoPacket.json";
import { letters, LiveReview } from "./ReviewDesk";
import { CitedName } from "./CitedName";
import "./WorkflowTour.css";

const steps = [
  ["dashboard", "Dashboard"],
  ["upload", "Upload a PDF"],
  ["extraction", "Inspect extraction"],
  ["verification", "Review findings"],
] as const;
type Case = (typeof packet.cases)[number];
const selectionKey = "vendorproof.walkthrough.sample.v1";
const pdf = (name: string) => "/demo/packet/" + name + ".pdf";
const stepLink = (step: string) => "?step=" + step;
const outcomes: Record<string, string> = {
  conflict: "Account holder mismatch",
  exact_match: "Account holder matches",
  insufficient: "Account holder unconfirmed",
};

function savedCase() {
  try {
    return packet.cases.find(
      (row) => row.id === sessionStorage.getItem(selectionKey),
    );
  } catch {
    return undefined;
  }
}

function SampleIntake({
  current,
  onSelect,
}: {
  current?: Case;
  onSelect: (row: Case) => void;
}) {
  const [edition, setEdition] = useState(current?.id ?? "original");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  async function attach(file?: File) {
    if (active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    setMessage("");
    setError("");
    try {
      if (
        file &&
        (!file.name.toLowerCase().endsWith(".pdf") ||
          (file.type &&
            !["application/pdf", "application/octet-stream"].includes(
              file.type,
            )))
      ) {
        throw Error("Choose a PDF file.");
      }
      let source: Blob;
      if (file) {
        source = file;
      } else {
        setMessage("Loading the published sample…");
        const reply = await fetch(pdf(edition), {
          credentials: "omit",
          signal: controller.signal,
        });
        if (!reply.ok)
          throw Error("The sample could not be loaded. Try again.");
        source = await reply.blob();
      }
      if (!source.size || source.size > 5 * 1024 * 1024)
        throw Error("Choose a non-empty PDF up to 5 MiB.");
      setMessage("Reading PDF bytes and checking its fingerprint…");
      const bytes = await source.arrayBuffer();
      const prefix = new Uint8Array(bytes, 0, Math.min(bytes.byteLength, 5));
      if (String.fromCharCode(...prefix) !== "%PDF-")
        throw Error("This file does not have a PDF header.");
      const digest = await crypto.subtle.digest("SHA-256", bytes);
      const hash = Array.from(new Uint8Array(digest), (b) =>
        b.toString(16).padStart(2, "0"),
      ).join("");
      const row = packet.cases.find((c) =>
        c.citations.some((ref) => ref.file === c.id && ref.sha256 === hash),
      );
      if (!row)
        throw Error(
          "This PDF is outside the published sample set. It stayed on your device. Choose a sample bank letter to continue.",
        );
      if (!file && row.id !== edition)
        throw Error(
          "The published PDF differs from the selected edition. Try again.",
        );
      if (controller.signal.aborted) return;
      onSelect(row);
      setEdition(row.id);
      setMessage(
        letters[row.id] +
          " attached to the demo. Inspect its recorded extraction next.",
      );
    } catch (e) {
      if (!controller.signal.aborted) {
        setMessage("");
        setError(
          e instanceof TypeError
            ? "The sample could not be read. Try loading it again."
            : e instanceof Error
              ? e.message
              : "The sample could not be read.",
        );
      }
    } finally {
      if (!controller.signal.aborted) setBusy(false);
      active.current = null;
    }
  }
  return (
    <>
      <h2 tabIndex={-1}>Attach a sample bank letter</h2>
      <p>
        The registration is on file. Choose a fictional bank letter to compare.
        Files you select stay in this browser. Only the four published sample
        PDFs can join the walkthrough.
      </p>
      <div className="walk-intake">
        <div>
          <label>
            Bank letter edition
            <select
              value={edition}
              disabled={busy}
              onChange={(e) => setEdition(e.target.value)}
            >
              {packet.cases.map((c) => (
                <option key={c.id} value={c.id}>
                  {letters[c.id]}
                </option>
              ))}
            </select>
          </label>
          <button disabled={busy} onClick={() => void attach()}>
            Use sample PDF
          </button>
          <a download href={pdf(edition)}>
            Download selected sample PDF
          </a>
        </div>
        <div
          className={"walk-drop" + (dragging ? " dragging" : "")}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            if (busy) return;
            if (e.dataTransfer.files.length !== 1) {
              setMessage("");
              setError("Drop one sample PDF at a time.");
              return;
            }
            void attach(e.dataTransfer.files[0]);
          }}
        >
          <label>
            Choose a sample PDF
            <input
              type="file"
              accept=".pdf,application/pdf"
              disabled={busy}
              onChange={(e) => {
                const chosen = e.target.files?.[0];
                e.target.value = "";
                if (chosen) void attach(chosen);
              }}
            />
          </label>
          <small>Or drop a sample here · Maximum 5 MiB</small>
        </div>
      </div>
      {busy && <progress aria-label="Checking sample PDF" />}
      <p role="status">{message}</p>
      {error && <p role="alert">{error}</p>}
      {current && <p>Current attachment · {letters[current.id]}</p>}
    </>
  );
}

function ExtractedFile({ name }: { name: keyof typeof packet.fields }) {
  return (
    <div className="walk-file">
      <h3>
        {name === "registration" ? "Company registration" : letters[name]}
      </h3>
      <ul>
        {packet.fields[name].map((f) => (
          <li key={f.label}>
            <span>{f.label}</span>
            <strong>{f.value}</strong>
            <details>
              <summary>Inspect source · page {f.page}</summary>
              <blockquote>{f.line}</blockquote>
              <p>
                {name}.pdf · page {f.page} ·{" "}
                {f.method === "ocr"
                  ? "Recorded OCR. Check the scan visually."
                  : "Embedded PDF text"}{" "}
                ·{" "}
                <a href={pdf(name)} download>
                  Download source PDF
                </a>
              </p>
            </details>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function WorkflowTour({ stepId }: { stepId: string | null }) {
  const [current, setCurrent] = useState<Case | undefined>(savedCase);
  const index = Math.max(
    0,
    steps.findIndex((s) => s[0] === stepId),
  );
  const step = steps[index][0];
  const panel = useRef<HTMLDivElement>(null);
  const previousStep = useRef(step);
  useEffect(() => {
    if (previousStep.current === step) return;
    previousStep.current = step;
    panel.current?.querySelector<HTMLElement>("h2:not([hidden] h2)")?.focus();
  }, [step]);
  const registration = packet.cases[0].citations.find(
    (c) => c.file === "registration",
  )!;
  function select(row: Case) {
    setCurrent(row);
    try {
      sessionStorage.setItem(selectionKey, row.id);
    } catch {
      /* Navigation still works in memory. */
    }
  }
  return (
    <div className="walk">
      <h1>Local workspace walkthrough</h1>
      <p className="walk-subtitle">
        Follow {registration.value} from intake to a first-payment review. This
        fictional case stays in your tab.
      </p>
      <nav className="walk-steps" aria-label="Local workflow steps">
        {steps.map(([id, label], i) => (
          <Link
            key={id}
            to={stepLink(id)}
            aria-current={id === step ? "step" : undefined}
          >
            {i + 1}. {label}
          </Link>
        ))}
      </nav>
      <div className="walk-panel" ref={panel}>
        {step === "dashboard" && (
          <>
            <h2 tabIndex={-1}>Supplier dashboard</h2>
            <dl className="walk-stats">
              {[
                ["Total suppliers", 1],
                ["Active suppliers", 1],
                ["Archived suppliers", 0],
                ["Documents", current ? 2 : 1],
                [
                  "Pending reviews",
                  current && current.outcome !== "exact_match" ? 1 : 0,
                ],
              ].map(([title, count]) => (
                <div key={title}>
                  <dt>{title}</dt>
                  <dd>{count}</dd>
                </div>
              ))}
            </dl>
            <h3>{registration.value}</h3>
            <dl className="availability-checks">
              <div>
                <dt>Verification status · bank holder</dt>
                <dd>
                  {current ? outcomes[current.outcome] : "Awaiting bank letter"}
                </dd>
              </div>
            </dl>
            <p>
              {current
                ? current.action
                : "The registration is on file. Attach a bank letter to start the comparison."}
            </p>
          </>
        )}
        {step === "upload" && (
          <SampleIntake current={current} onSelect={select} />
        )}
        {step === "extraction" && (
          <>
            <h2 tabIndex={-1}>Recorded extraction</h2>
            <p>
              Inspect each value against its source. The registration does not
              supply a registration number.
            </p>
            <ExtractedFile name="registration" />
            {current ? (
              <>
                <ExtractedFile
                  name={current.id as keyof typeof packet.fields}
                />
                {current.outcome === "insufficient" && (
                  <p role="note">Human review required. {current.action}</p>
                )}
              </>
            ) : (
              <p>
                No bank letter attached.{" "}
                <Link to={stepLink("upload")}>Choose a sample letter</Link>
              </p>
            )}
          </>
        )}
        <div hidden={step !== "verification"}>
          <h2 tabIndex={-1}>Review findings</h2>
          {current ? (
            <div key={current.id}>
              <p className="walk-tag">
                Recorded bank-holder check · {packet.version}
              </p>
              <h3>{outcomes[current.outcome]}</h3>
              <p>{current.explanation}</p>
              <dl className="walk-citations">
                {current.citations.map((ref, i) => (
                  <div key={ref.file}>
                    <dt>
                      {ref.file}.pdf · page {ref.page}
                    </dt>
                    <dd>
                      <CitedName
                        value={ref.value}
                        other={current.citations[1 - i]?.value}
                      />
                    </dd>
                  </div>
                ))}
              </dl>
              <p>{current.action}</p>
              <p>
                These records establish what the documents say. Bank ownership
                and payment approval need independent checks.
              </p>
              <LiveReview current={current} />
            </div>
          ) : (
            <p>
              The bank-holder check needs two documents.{" "}
              <Link to={stepLink("upload")}>Attach a sample bank letter</Link>{" "}
              to see a finding.
            </p>
          )}
        </div>
        <div className="walk-move">
          {index > 0 && (
            <Link to={stepLink(steps[index - 1][0])}>
              ← {steps[index - 1][1]}
            </Link>
          )}
          {index < steps.length - 1 && (
            <Link to={stepLink(steps[index + 1][0])}>
              {steps[index + 1][1]} →
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
