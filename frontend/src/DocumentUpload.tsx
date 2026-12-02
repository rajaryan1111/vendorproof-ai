import { useEffect, useRef, useState } from "react";
import { apiBase } from "./api";

type Props = {
  supplierId: string;
  documents: { id: string; filename: string }[];
  onStored: () => void;
  onSignIn: () => void;
};

export function DocumentUpload({
  supplierId,
  documents,
  onStored,
  onSignIn,
}: Props) {
  const [file, setFile] = useState<File>();
  const [replacement, setReplacement] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const active = useRef<XMLHttpRequest | null>(null);
  const retryId = useRef<string | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  useEffect(
    () => () => {
      active.current?.abort();
    },
    [],
  );
  function select(files: ArrayLike<File> | null) {
    const next = files?.length === 1 ? files[0] : undefined;
    const problem = !next
      ? "Select one PDF at a time."
      : next.size > 5 * 1024 * 1024
        ? "Choose a PDF up to 5 MiB."
        : !next.size ||
            !/^[a-z0-9][a-z0-9_. -]*\.pdf$/i.test(next.name) ||
            next.name.length > 160
          ? "Choose a nonempty PDF with a plain filename."
          : "";
    retryId.current = null;
    setFile(problem ? undefined : next);
    setError(problem);
    setMessage("");
  }
  function upload() {
    if (!file || active.current) return;
    const xhr = new XMLHttpRequest();
    active.current = xhr;
    setBusy(true);
    setError("");
    setMessage("Transferring PDF…");
    retryId.current ??= crypto.randomUUID();
    const query = new URLSearchParams({ upload_id: retryId.current });
    if (replacement) query.set("replaces", replacement);
    xhr.open(
      "POST",
      apiBase + "/suppliers/" + supplierId + "/documents?" + query,
    );
    xhr.withCredentials = true;
    xhr.timeout = 90000;
    xhr.responseType = "json";
    xhr.setRequestHeader("X-VP-Request", "1");
    xhr.setRequestHeader("X-Filename", file.name);
    xhr.setRequestHeader("Content-Type", "application/pdf");
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable)
        setMessage(
          e.loaded === e.total
            ? "Waiting for server checks…"
            : "Transferring PDF · " +
                Math.floor((100 * e.loaded) / e.total) +
                "%",
        );
    };
    function finish() {
      active.current = null;
      setBusy(false);
      setMessage("");
    }
    xhr.onerror = xhr.ontimeout = () => {
      finish();
      setError(
        "Connection interrupted. Check the document list before retrying.",
      );
    };
    xhr.onload = () => {
      finish();
      if (xhr.status === 401) {
        onSignIn();
        return;
      }
      if (
        xhr.status !== 201 ||
        xhr.response?.status !== "stored" ||
        !xhr.response.id
      ) {
        setError(
          xhr.status >= 500
            ? "Document service temporarily unavailable."
            : "Upload rejected. Check the PDF and your access.",
        );
        return;
      }
      setMessage("PDF stored. Check processing below.");
      setFile(undefined);
      setReplacement("");
      if (picker.current) picker.current.value = "";
      onStored();
    };
    xhr.send(file);
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        upload();
      }}
    >
      <fieldset disabled={busy}>
        <legend>Upload a document</legend>
        <div
          className="upload-zone"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            if (!busy) select(e.dataTransfer.files);
          }}
        >
          <strong>Drop a PDF here</strong>
          <label>
            PDF document
            <input
              ref={picker}
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => select(e.target.files)}
            />
          </label>
          <small>{file?.name ?? "One PDF, up to 5 MiB"}</small>
        </div>
        {!!documents.length && (
          <label>
            Document version
            <select
              value={replacement}
              onChange={(e) => {
                retryId.current = null;
                setReplacement(e.target.value);
              }}
            >
              <option value="">New document</option>
              {documents.map((d) => (
                <option key={d.id} value={d.id}>
                  Replace {d.filename}
                </option>
              ))}
            </select>
          </label>
        )}
        <button disabled={!file || busy}>
          {error && file ? "Retry upload" : "Upload PDF"}
        </button>
      </fieldset>
      <p role="status">{message}</p>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
