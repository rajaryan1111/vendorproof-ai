import { Link, NavLink, useSearchParams } from "react-router-dom";

import { WorkflowTour } from "./WorkflowTour";
import { ReviewDesk } from "./ReviewDesk";

const examples = [
  {
    id: "matching",
    title: "Matching names",
    registration: "Orchid Ltd",
    tax: "Orchid Ltd",
    finding: "Exact match",
    next: "Review the rest of the requirements before making a supplier decision.",
  },
  {
    id: "alias",
    title: "Different legal suffixes",
    registration: "Orchid Pvt Ltd",
    tax: "Orchid Private Limited",
    finding: "Normalized match",
    next: "Check whether your policy allows these legal suffixes to be treated as equivalent.",
  },
  {
    id: "conflict",
    title: "Conflicting names",
    registration: "Orchid Limited",
    tax: "Flint Limited",
    finding: "Name conflict",
    next: "Check which record is correct and request a correction if needed.",
  },
];

export function PublicDemo() {
  const [params] = useSearchParams();
  const current =
    examples.find(({ id }) => id === params.get("case")) ?? examples[0];

  const view = params.has("step")
    ? "tour"
    : params.has("case")
      ? "examples"
      : "desk";
  return (
    <main className="public-demo">
      <header className="demo-masthead">
        <strong>VendorProof AI</strong>
        <nav aria-label="Public demo">
          <a href="/coverage.html">Coverage check</a>
          <Link to="/demo" aria-current={view === "desk" ? "page" : undefined}>
            Review desk
          </Link>
          <Link
            to="?step=dashboard"
            aria-current={view === "tour" ? "page" : undefined}
          >
            Local walkthrough
          </Link>
          <Link
            to="?case=matching"
            aria-current={view === "examples" ? "page" : undefined}
          >
            Name examples
          </Link>
        </nav>
      </header>
      <p className="demo-disclosure">
        Public demo · Fictional supplier records
      </p>
      {view === "desk" && <ReviewDesk letter={params.get("letter")} />}
      {view === "tour" && <WorkflowTour stepId={params.get("step")} />}
      {view === "examples" && (
        <>
          <h1 id="sample-cases">Try a sample comparison</h1>
          <p>
            Compare company names from two sample records and see how a reviewer
            would follow up.
          </p>
          <p>
            These examples use fictional records and prewritten findings. No
            verification or OCR runs here.
          </p>
          <nav aria-label="Sample cases">
            {examples.map(({ id, title }) => (
              <Link
                key={id}
                to={{
                  pathname: "/demo",
                  search: "?case=" + id,
                  hash: "#sample-cases",
                }}
                className={id === current.id ? "active" : undefined}
                aria-current={id === current.id ? "true" : undefined}
              >
                {title}
              </Link>
            ))}
          </nav>
          <section aria-labelledby="demo-case">
            <h2 id="demo-case">{current.title}</h2>
            <dl className="availability-checks">
              <div>
                <dt>Company registration · legal name</dt>
                <dd>{current.registration}</dd>
              </div>
              <div>
                <dt>Tax registration · registered name</dt>
                <dd>{current.tax}</dd>
              </div>
            </dl>
            <h3>Example finding</h3>
            <p>
              <strong>{current.finding}</strong>
            </p>
            <h3>Reviewer follow-up</h3>
            <p>{current.next}</p>
          </section>
        </>
      )}
      <footer>
        <p>Only fictional records are available here. Private PDFs stay on your device.</p>
        <NavLink to="/login">Hosted service status</NavLink>
      </footer>
    </main>
  );
}
