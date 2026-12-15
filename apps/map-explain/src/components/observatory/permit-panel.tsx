import { useState } from "react";
import { request } from "../../lib/observatory/api";
import { Field } from "./shared";

type Summary = {
  total_records: number;
  demo_only_records: number;
  live_monitored_only_records: number;
  mixed_demo_and_live_records: number;
  provenance_unknown_records: number;
  agency_count: number;
  county_count: number;
  latest_observation: string | null;
  publication_authorized: false;
  publication_status: string;
};

type PermitItem = {
  id: string;
  agency: string | null;
  permit_no: string | null;
  sequence: string | null;
  title: string | null;
  status: string | null;
  county: string | null;
  source_url: string | null;
  first_seen: string | null;
  last_seen: string | null;
  data_status: "demo" | "live_monitored" | "mixed_demo_and_live" | "provenance_unknown";
  has_coordinates: boolean;
  location_review_status: "not_reviewed";
  publication_authorized: false;
};

type PermitPage = {
  items: PermitItem[];
  total: number;
  limit: number;
  offset: number;
  publication_authorized: false;
  publication_status: string;
};

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function validateSummary(value: unknown): Summary {
  if (
    !record(value) ||
    value.publication_authorized !== false ||
    !["total_records", "demo_only_records", "live_monitored_only_records",
      "mixed_demo_and_live_records", "provenance_unknown_records",
      "agency_count", "county_count"].every(
      (key) => Number.isSafeInteger(value[key]) && Number(value[key]) >= 0,
    ) ||
    !(value.latest_observation === null || typeof value.latest_observation === "string")
  ) {
    throw new Error("Permit Intelligence returned an invalid summary contract.");
  }
  return value as Summary;
}

function validatePage(value: unknown): PermitPage {
  if (
    !record(value) ||
    value.publication_authorized !== false ||
    !Array.isArray(value.items) ||
    !Number.isSafeInteger(value.total) ||
    !Number.isSafeInteger(value.limit) ||
    !Number.isSafeInteger(value.offset)
  ) {
    throw new Error("Permit Intelligence returned an invalid records response.");
  }
  const allowed = new Set([
    "demo", "live_monitored", "mixed_demo_and_live", "provenance_unknown",
  ]);
  for (const item of value.items) {
    if (
      !record(item) ||
      typeof item.id !== "string" ||
      !allowed.has(String(item.data_status)) ||
      typeof item.has_coordinates !== "boolean" ||
      item.location_review_status !== "not_reviewed" ||
      item.publication_authorized !== false ||
      (item.source_url !== null &&
        (typeof item.source_url !== "string" ||
          !item.source_url.startsWith("https://")))
    ) {
      throw new Error("Permit Intelligence returned a record outside the safe projection.");
    }
  }
  return value as PermitPage;
}

function label(status: PermitItem["data_status"]) {
  return {
    demo: "Demo records",
    live_monitored: "Live-monitored records",
    mixed_demo_and_live: "Mixed demo + monitored",
    provenance_unknown: "Provenance unknown",
  }[status];
}

export function PermitPanel({
  token,
  setToken,
  busy,
  perform,
}: {
  token: string;
  setToken: (value: string) => void;
  busy: boolean;
  perform: (action: () => void | Promise<void>) => void;
}) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [items, setItems] = useState<PermitItem[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [agency, setAgency] = useState("");
  const [county, setCounty] = useState("");
  const [status, setStatus] = useState("");
  const [loaded, setLoaded] = useState(false);

  function load() {
    perform(async () => {
      const nextSummary = validateSummary(
        await request<unknown>("permit-intelligence/summary", token),
      );
      const params = new URLSearchParams({ limit: "50", offset: "0" });
      if (q.trim()) params.set("q", q.trim());
      if (agency.trim()) params.set("agency", agency.trim());
      if (county.trim()) params.set("county", county.trim());
      if (status.trim()) params.set("status", status.trim());
      const page = validatePage(
        await request<unknown>(`permit-intelligence/permits?${params.toString()}`, token),
      );
      setSummary(nextSummary);
      setItems(page.items);
      setTotal(page.total);
      setLoaded(true);
    });
  }

  return (
    <>
      <div className="tag">06 / PERMIT INTELLIGENCE · PRIVATE REVIEW</div>
      <h1>
        Follow regulatory activity.
        <br />
        <em>Keep the evidence attached.</em>
      </h1>
      <p>
        Search the existing Permit Intelligence store through the authenticated
        read-only service. This is an internal review surface, not a public
        permit feed or an agency determination.
      </p>
      <Field label="Private workspace token · memory only">
        <input
          type="password"
          autoComplete="off"
          value={token}
          onChange={(event) => setToken(event.target.value)}
        />
      </Field>
      <div className="field-grid">
        <Field label="Permit number or title">
          <input value={q} maxLength={120} onChange={(event) => setQ(event.target.value)} />
        </Field>
        <Field label="Agency">
          <input value={agency} maxLength={120} onChange={(event) => setAgency(event.target.value)} />
        </Field>
        <Field label="County">
          <input value={county} maxLength={120} onChange={(event) => setCounty(event.target.value)} />
        </Field>
        <Field label="Status">
          <input value={status} maxLength={120} onChange={(event) => setStatus(event.target.value)} />
        </Field>
      </div>
      <button className="primary" disabled={busy} onClick={load}>
        Search permit records <span>↗</span>
      </button>
      <p className="small">
        Requests are read-only. Applicant names, document text, local file paths,
        and coordinates are not returned. Coordinates remain withheld pending
        location review. Results are never marked publication-authorized.
      </p>
      {summary && (
        <section className="analysis-result" aria-label="Permit Intelligence coverage">
          <div className="tag">LOCAL DATABASE INVENTORY · NOT STATEWIDE COVERAGE</div>
          <h3>{summary.total_records.toLocaleString()} permit records indexed</h3>
          <div className="result-list">
            <div className="record"><strong>{summary.demo_only_records}</strong><span>Demo-only</span></div>
            <div className="record"><strong>{summary.live_monitored_only_records}</strong><span>Live-monitored only</span></div>
            <div className="record"><strong>{summary.mixed_demo_and_live_records}</strong><span>Mixed provenance</span></div>
            <div className="record"><strong>{summary.provenance_unknown_records}</strong><span>Provenance unknown</span></div>
          </div>
          <p className="small">
            {summary.agency_count} agencies · {summary.county_count} counties ·
            Latest observation: {summary.latest_observation ?? "unknown"}.
          </p>
          <p className="small">
            Publication blocked pending source-rights, privacy, and record-level review.
          </p>
        </section>
      )}
      {loaded && (
        <section className="analysis-result" aria-label="Permit search results">
          <div className="tag">SEARCH RESULTS · {total.toLocaleString()} MATCHES</div>
          {items.length === 0 ? (
            <p>No records match these filters in the local database.</p>
          ) : (
            <div className="result-list">
              {items.map((item) => (
                <article className="record" key={item.id}>
                  <strong>{item.permit_no || item.id}{item.sequence ? ` / ${item.sequence}` : ""}</strong>
                  <span>{item.title || "Untitled source record"}</span>
                  <span>{[item.agency, item.county, item.status].filter(Boolean).join(" · ")}</span>
                  <span>{label(item.data_status)} · {item.has_coordinates ? "Location review pending" : "No coordinates recorded"}</span>
                  {item.source_url && (
                    <a href={item.source_url} target="_blank" rel="noopener noreferrer">
                      Open source record ↗
                    </a>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      )}
    </>
  );
}
