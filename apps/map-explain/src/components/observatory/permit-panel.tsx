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

function safeHref(value: unknown): value is string {
  if (typeof value !== "string") return false;
  try {
    const url = new URL(value);
    return url.protocol === "https:" && Boolean(url.hostname) &&
      !url.username && !url.password &&
      url.hostname !== "localhost" && !url.hostname.endsWith(".local");
  } catch {
    return false;
  }
}

function validateSummary(value: unknown): Summary {
  if (!record(value)) {
    throw new Error("Permit Intelligence returned an invalid summary contract.");
  }
  const data = value;
  const numericFields = [
    "total_records", "demo_only_records", "live_monitored_only_records",
    "mixed_demo_and_live_records", "provenance_unknown_records",
    "agency_count", "county_count",
  ];
  if (
    data.publication_authorized !== false ||
    !numericFields.every((key) =>
      Number.isSafeInteger(data[key]) && Number(data[key]) >= 0,
    ) ||
    !(data.latest_observation === null || typeof data.latest_observation === "string")
  ) {
    throw new Error("Permit Intelligence returned an invalid summary contract.");
  }
  return data as Summary;
}

function validatePage(value: unknown): PermitPage {
  if (!record(value)) {
    throw new Error("Permit Intelligence returned an invalid records response.");
  }
  const data = value;
  if (
    data.publication_authorized !== false ||
    !Array.isArray(data.items) ||
    !Number.isSafeInteger(data.total) ||
    !Number.isSafeInteger(data.limit) ||
    !Number.isSafeInteger(data.offset)
  ) {
    throw new Error("Permit Intelligence returned an invalid records response.");
  }
  const allowed = new Set([
    "demo", "live_monitored", "mixed_demo_and_live", "provenance_unknown",
  ]);
  const fields = new Set([
    "id", "agency", "permit_no", "sequence", "title", "status", "county",
    "source_url", "first_seen", "last_seen", "data_status", "has_coordinates",
    "location_review_status", "publication_authorized",
  ]);
  for (const item of data.items) {
    if (
      !record(item) ||
      Object.keys(item).some((key) => !fields.has(key)) ||
      typeof item.id !== "string" ||
      !item.id ||
      !allowed.has(String(item.data_status)) ||
      typeof item.has_coordinates !== "boolean" ||
      item.location_review_status !== "not_reviewed" ||
      item.publication_authorized !== false ||
      !["agency", "permit_no", "sequence", "title", "status", "county",
        "first_seen", "last_seen"].every(
        (key) => item[key] === null || typeof item[key] === "string",
      ) ||
      (item.source_url !== null && !safeHref(item.source_url))
    ) {
      throw new Error("Permit Intelligence returned a record outside the safe projection.");
    }
  }
  if (data.items.length > Number(data.limit) || Number(data.offset) < 0) {
    throw new Error("Permit Intelligence returned invalid pagination metadata.");
  }
  return data as PermitPage;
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
  const [nextOffset, setNextOffset] = useState(0);
  const [q, setQ] = useState("");
  const [agency, setAgency] = useState("");
  const [county, setCounty] = useState("");
  const [status, setStatus] = useState("");
  const [loaded, setLoaded] = useState(false);

  function resetResults() {
    setLoaded(false);
    setItems([]);
    setTotal(0);
    setNextOffset(0);
    setSummary(null);
  }

  function fetchPage(offset: number) {
    const params = new URLSearchParams({ limit: "50", offset: String(offset) });
    if (q.trim()) params.set("q", q.trim());
    if (agency.trim()) params.set("agency", agency.trim());
    if (county.trim()) params.set("county", county.trim());
    if (status.trim()) params.set("status", status.trim());
    return request<unknown>(
      `permit-intelligence/permits?${params.toString()}`,
      token,
    ).then(validatePage);
  }

  function loadMore() {
    perform(async () => {
      const page = await fetchPage(nextOffset);
      setItems((current) => [...current, ...page.items]);
      setNextOffset(nextOffset + page.items.length);
    });
  }

  function load() {
    perform(async () => {
      const nextSummary = validateSummary(
        await request<unknown>("permit-intelligence/summary", token),
      );
      const page = await fetchPage(0);
      setSummary(nextSummary);
      setItems(page.items);
      setTotal(page.total);
      setNextOffset(page.items.length);
      setLoaded(true);
    });
  }

  return (
    <>
      <div className="tag">06 / PERMIT INTELLIGENCE · PRIVATE REVIEW</div>
      <h1>
        Follow regulatory activity.
        <br />
        <em>Keep source lineage visible.</em>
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
          onChange={(event) => { setToken(event.target.value); resetResults(); }}
        />
      </Field>
      <div className="field-grid">
        <Field label="Permit number or title">
          <input value={q} maxLength={120} onChange={(event) => { setQ(event.target.value); resetResults(); }} />
        </Field>
        <Field label="Agency">
          <input value={agency} maxLength={120} onChange={(event) => { setAgency(event.target.value); resetResults(); }} />
        </Field>
        <Field label="County">
          <input value={county} maxLength={120} onChange={(event) => { setCounty(event.target.value); resetResults(); }} />
        </Field>
        <Field label="Status">
          <input value={status} maxLength={120} onChange={(event) => { setStatus(event.target.value); resetResults(); }} />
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
          <div className="tag">SEARCH RESULTS · SHOWING {items.length} OF {total.toLocaleString()} MATCHES</div>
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
          {items.length < total && nextOffset <= 10_000 && (
            <button disabled={busy} onClick={loadMore}>Load next 50 records</button>
          )}
          {items.length < total && nextOffset > 10_000 && (
            <p className="small">
              The private review API caps offset pagination at 10,000 records.
              Narrow the filters to inspect a smaller result set.
            </p>
          )}
        </section>
      )}
    </>
  );
}
