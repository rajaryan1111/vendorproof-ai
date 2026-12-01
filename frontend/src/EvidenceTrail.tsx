import { useEffect, useId, useState } from "react";
import { apiBase } from "./api";
import "./EvidenceTrail.css";

type Passage = {
  page: number;
  segment: number;
  start: number;
  end: number;
  method: string;
  before: string;
  match: string;
  after: string;
  clipped: boolean;
  next_line?: { segment: number; text: string } | null;
};
export type TrailDocument = {
  id: string;
  filename: string;
  pages: number;
  matches: number;
  passages: Passage[];
};
type TrailBatch = { documents: TrailDocument[]; next: string | null };
type Source =
  | { supplierId: string }
  | { demo: Record<string, Record<string, TrailDocument>>; letter: string };
const topics = [
  { id: "identity", label: "Company identity" },
  { id: "bank", label: "Bank details" },
  { id: "validity", label: "Coverage dates" },
] as const;
type Topic = (typeof topics)[number]["id"];

function Documents({
  documents,
  base,
  publicFiles,
}: {
  documents: TrailDocument[];
  base: string;
  publicFiles: boolean;
}) {
  if (!documents.length)
    return <p role="status">No active documents in this batch.</p>;
  return (
    <ul className="trail-documents">
      {documents.map((doc) => (
        <li key={doc.id}>
          <div className="trail-document-title">
            <strong>{doc.filename}</strong>
            {doc.pages > 0 && (
              <small>
                {doc.pages} {doc.pages === 1 ? "page" : "pages"} searched
              </small>
            )}
          </div>
          {doc.pages === 0 ? (
            <p>Latest extraction unavailable.</p>
          ) : !doc.matches ? (
            <p>No matching label in the extracted text.</p>
          ) : (
            <>
              {doc.passages.length < doc.matches && (
                <p>
                  Showing {doc.passages.length} of {doc.matches} label matches.
                </p>
              )}
              {doc.passages.map((p) => (
                <div
                  className="trail-passage"
                  key={[p.page, p.segment, p.start].join(":")}
                >
                  <div className="trail-citation">
                    <span>
                      Page {p.page} · {p.method === "ocr" ? "OCR" : "PDF text"}
                    </span>
                    <a
                      href={
                        base +
                        encodeURIComponent(doc.id) +
                        (publicFiles ? ".pdf" : "") +
                        "#page=" +
                        p.page
                      }
                      target="_blank"
                      rel="noreferrer"
                      aria-label={
                        (publicFiles ? "Open " : "Download ") +
                        doc.filename +
                        ", cited page " +
                        p.page
                      }
                    >
                      {publicFiles ? "Open page ↗" : "Download PDF"}
                    </a>
                  </div>
                  <blockquote>
                    {p.before}
                    <mark>{p.match}</mark>
                    {p.after}
                    {p.clipped && "…"}
                  </blockquote>
                  {p.next_line && (
                    <p className="trail-neighbor">
                      <strong>Next OCR line</strong> {p.next_line.text}
                    </p>
                  )}
                </div>
              ))}
            </>
          )}
        </li>
      ))}
    </ul>
  );
}

function PrivateBatch({
  supplierId,
  topic,
}: {
  supplierId: string;
  topic: Topic;
}) {
  const [cursors, setCursors] = useState<(string | null)[]>([null]);
  const cursor = cursors[cursors.length - 1];
  const [attempt, setAttempt] = useState(0);
  const [batch, setBatch] = useState<TrailBatch | null>(null);
  const [error, setError] = useState(false);
  const base = apiBase + "/suppliers/" + encodeURIComponent(supplierId);
  useEffect(() => {
    const abort = new AbortController();
    const params = new URLSearchParams({ topic });
    if (cursor) params.set("after", cursor);
    async function load() {
      try {
        const result = await fetch(
          base + "/verification/evidence-trail?" + params,
          {
            credentials: "include",
            cache: "no-store",
            headers: { "X-VP-Request": "1" },
            signal: abort.signal,
          },
        );
        if (!result.ok) throw new Error("Trail unavailable");
        const data: TrailBatch = await result.json();
        if (!abort.signal.aborted) setBatch(data);
      } catch {
        if (!abort.signal.aborted) setError(true);
      }
    }
    void load();
    return () => abort.abort();
  }, [base, topic, cursor, attempt]);

  if (error)
    return (
      <p role="alert">
        Could not load the source passages. Check your access and connection.{" "}
        <button
          type="button"
          onClick={() => {
            setError(false);
            setAttempt((x) => x + 1);
          }}
        >
          Try again
        </button>
      </p>
    );
  if (!batch) return <p role="status">Searching the latest extractions…</p>;
  return (
    <>
      <Documents
        documents={batch.documents}
        base={base + "/documents/"}
        publicFiles={false}
      />
      {(cursors.length > 1 || batch.next) && (
        <div className="trail-pagination">
          <span>
            Document batch {cursors.length}
            {batch.next ? " · More documents available" : ""}
          </span>
          {cursors.length > 1 && (
            <button
              type="button"
              onClick={() => {
                setBatch(null);
                setCursors((prev) => prev.slice(0, -1));
              }}
            >
              Previous documents
            </button>
          )}
          {batch.next && (
            <button
              type="button"
              onClick={() => {
                setBatch(null);
                setCursors((prev) => [...prev, batch.next]);
              }}
            >
              Next documents
            </button>
          )}
        </div>
      )}
    </>
  );
}

function TrailPanel({ source }: { source: Source }) {
  const [open, setOpen] = useState(false);
  const [topic, setTopic] = useState<Topic>("identity");
  const panel = useId();
  return (
    <section className="evidence-trail" aria-label="Source passages">
      <button
        type="button"
        className="trail-toggle"
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen(!open)}
      >
        <span>Find source passages</span>
        <span aria-hidden="true">{open ? "−" : "+"}</span>
      </button>
      <div id={panel} hidden={!open}>
        {open && (
          <>
            <p className="trail-help">
              Choose a topic to find its labels in the extracted text. Open the
              PDF to read the surrounding page.
            </p>
            <div
              className="trail-topics"
              role="group"
              aria-label="Evidence topic"
            >
              {topics.map((t) => (
                <button
                  type="button"
                  key={t.id}
                  aria-pressed={topic === t.id}
                  onClick={() => setTopic(t.id)}
                >
                  {t.label}
                </button>
              ))}
            </div>
            {"demo" in source ? (
              <Documents
                documents={[
                  source.demo.registration[topic],
                  source.demo[source.letter][topic],
                ]}
                base="/demo/packet/"
                publicFiles
              />
            ) : (
              <PrivateBatch
                key={topic}
                supplierId={source.supplierId}
                topic={topic}
              />
            )}
          </>
        )}
      </div>
    </section>
  );
}

export function EvidenceTrail(source: Source) {
  return (
    <TrailPanel
      key={"demo" in source ? source.letter : source.supplierId}
      source={source}
    />
  );
}
