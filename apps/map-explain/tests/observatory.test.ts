import assert from "node:assert/strict";
import test from "node:test";
import {
  acknowledge,
  change,
  clone,
  demoState,
  geometryErrors,
  makeLayer,
  validateProject,
  type Feature,
} from "../src/lib/observatory/model.js";
import { answerProject, coverage } from "../src/lib/observatory/analysis.js";
import {
  DEFAULT_PREP,
  prepare,
  reprojectGeometry,
  xmlToGeoJSON,
} from "../src/lib/observatory/prep.js";
import { mergeProjects } from "../src/lib/observatory/merge.js";
import { layerCSV, projectBundle } from "../src/lib/observatory/export.js";
import {
  archiveProject,
  readRecoveryCopies,
  recoveredProject,
  type RecoveryCopy,
} from "../src/lib/observatory/recovery.js";
const point = (id: string, x: number, y: number, demand = 1): Feature => ({
  type: "Feature",
  id,
  geometry: { type: "Point", coordinates: [x, y] },
  properties: { name: id, demand },
});
const demand = makeLayer("Demand [A]", [
  point("here", 0, 0, 1),
  point("far", 0.02, 0, 10),
]);
const supply = makeLayer("Supply", [point("site", 0, 0)]);

test("coverage keeps every demand point, reports a real distance and reproducible weighted score", () => {
  const result = coverage(demand, supply, 1000, "demand", 1, 1);
  assert.equal(result.layer.features.length, 2);
  const far = result.layer.features.find((f) => f.id === "far")!;
  assert.ok(Math.abs(Number(far.properties.nearest_m) - 2223.9) < 1);
  assert.equal(far.properties.gap, true);
  assert.ok(Math.abs(Number(far.properties.score) - 87.065) < 0.1);
  assert.equal(
    result.layer.features.find((f) => f.id === "here")!.properties.score,
    0,
  );
  assert.throws(() => coverage(demand, supply, -1, "", 1, 1));
  assert.throws(() => coverage(demand, supply, 1000, "absent", 1, 1));
  assert.throws(() => coverage(demand, supply, 1000, "", 0, 0));
});

test("strict questions escape layer names and reject compound constraints instead of dropping them", () => {
  const layers = [demand, supply];
  assert.equal(
    answerProject("Show Demand [A] beyond 1000 m of Supply", layers).rows
      .length,
    1,
  );
  assert.equal(
    answerProject("Rank Demand [A] nearest to Supply", layers).rows[0].id,
    "here",
  );
  for (const q of [
    "Show Demand [A] within -10 m of Supply",
    "Show Demand [A] within 1 km of Supply and only urgent",
    "Rank Demand [A] nearest to Supply in Boston",
    "Count Demand [A] in Supply",
    "Drive to Supply",
  ])
    assert.throws(() => answerProject(q, layers));
  const derived = makeLayer("Demand [A] coverage", [point("copy", 1, 1)]);
  assert.equal(
    answerProject("Show Demand [A] coverage", [...layers, derived]).layer.id,
    derived.id,
  );
});

test("polygon count excludes a point in a hole and retains the polygon geometry", () => {
  const zones = makeLayer("Zones", [
    {
      type: "Feature",
      id: "zone",
      properties: {},
      geometry: {
        type: "Polygon",
        coordinates: [
          [
            [-1, -1],
            [1, -1],
            [1, 1],
            [-1, 1],
            [-1, -1],
          ],
          [
            [-0.1, -0.1],
            [0.1, -0.1],
            [0.1, 0.1],
            [-0.1, 0.1],
            [-0.1, -0.1],
          ],
        ],
      },
    },
  ]);
  const result = answerProject("Count People in Zones", [
    makeLayer("People", [
      point("hole", 0, 0),
      point("inside", 0.5, 0.5),
      point("outside", 2, 2),
    ]),
    zones,
  ]);
  assert.equal(result.rows[0].value, 1);
  assert.deepEqual(
    result.layer.features[0].geometry,
    zones.features[0].geometry,
  );
});

test("XML prep preserves feature counts above the former 2,000-feature limit", () => {
  const source = "<gpx>" + '<wpt lon="1" lat="2"/>'.repeat(2001) + "</gpx>";
  const parsed = JSON.parse(xmlToGeoJSON(source, "gpx"));
  assert.equal(parsed.features.length, 2001);
});

test("prep transforms known Web Mercator coordinates and records explicit fixes", () => {
  const transformed = reprojectGeometry(
    { type: "Point", coordinates: [111319.49079327357, 111325.1428663851] },
    "EPSG:3857",
  );
  const [x, y] = transformed.coordinates as number[];
  assert.ok(Math.abs(x - 1) < 1e-9 && Math.abs(y - 1) < 1e-9);
  const source = JSON.stringify({
    type: "FeatureCollection",
    features: [
      {
        type: "Feature",
        properties: { "Site Name": "Test", empty: null },
        geometry: {
          type: "Polygon",
          coordinates: [
            [
              [0, 0],
              [1, 0],
              [1, 1],
            ],
          ],
        },
      },
    ],
  });
  assert.equal(prepare(source, "open.geojson").layer, null);
  const result = prepare(source, "open.geojson", {
    ...DEFAULT_PREP,
    closeRings: true,
    dropEmpty: true,
  });
  assert.equal(result.layer?.features[0].properties.site_name, "Test");
  assert.equal(
    Object.hasOwn(result.layer!.features[0].properties, "empty"),
    false,
  );
  assert.equal(geometryErrors(result.layer!.features[0].geometry).length, 0);
  assert.match(result.layer!.steps[0].detail, /close rings=true/);
});

test("GPX routes remain ordered LineStrings instead of becoming unrelated waypoints", () => {
  const source = `<gpx><wpt lon="9" lat="8"><name>Waypoint</name></wpt><rte><name>Survey route</name><rtept lon="1" lat="2"/><rtept lon="3" lat="4"/></rte></gpx>`;
  const collection = JSON.parse(xmlToGeoJSON(source, "gpx"));
  assert.equal(collection.features.length, 2);
  assert.deepEqual(collection.features[0].geometry.coordinates, [9, 8]);
  assert.equal(collection.features[1].geometry.type, "LineString");
  assert.deepEqual(collection.features[1].geometry.coordinates, [[1, 2], [3, 4]]);
  assert.equal(collection.features[1].properties.name, "Survey route");
});

test("prep does not silently keep valid subsets or normalized field collisions", () => {
  const text = JSON.stringify({
    type: "FeatureCollection",
    features: [point("valid", 0, 0), point("bad", 200, 0)],
  });
  assert.equal(prepare(text, "input.geojson").layer, null);
  const accepted = prepare(text, "input.geojson", {
    ...DEFAULT_PREP,
    dropInvalid: true,
  });
  assert.equal(accepted.layer?.features.length, 1);
  assert.equal(accepted.rejected, 1);
  const collision = point("collision", 0, 0);
  collision.properties = { "Site Name": "a", site_name: "b" };
  assert.equal(
    prepare(JSON.stringify(collision), "collision.geojson").layer,
    null,
  );
  assert.throws(() =>
    reprojectGeometry({ type: "Point", coordinates: [0, 0] }, "EPSG:27700"),
  );
});

test("recovery keeps more than three copies and preserves histories beyond 100 entries", () => {
  const project = clone(demoState().project);
  project.history = Array.from({ length: 101 }, (_, i) => ({
    id: `history-${i}`,
    at: "2026-12-29",
    summary: "retained",
  }));
  let copies: RecoveryCopy[] = [];
  for (let i = 0; i < 4; i++) copies = archiveProject(project, `replacement-${i}`, copies);
  assert.equal(readRecoveryCopies(copies).length, 4);
  const restored = recoveredProject(copies[0]);
  assert.equal(restored.history.length, 102);
});

test("browser prep accepts more than the former feature ceiling", () => {
  const source = JSON.stringify({
    type: "FeatureCollection",
    features: Array.from({ length: 2001 }, (_, i) => point(`large-${i}`, 1, 2)),
  });
  const result = prepare(source, "large.geojson");
  assert.equal(result.layer?.features.length, 2001);
});

test("project validation accepts large collections, geometries, and histories within the byte budget", () => {
  const project = clone(demoState().project);
  const original = clone(project.layers[0]);
  const base = clone(original);
  base.features = Array.from({ length: 2001 }, (_, i) => point(`feature-${i}`, 1, 2));
  base.features.push({
    type: "Feature",
    id: "long-line",
    geometry: { type: "LineString", coordinates: Array.from({ length: 40001 }, () => [1, 2]) },
    properties: {},
  });
  base.steps = Array.from({ length: 101 }, () => ({ operation: "review", detail: "retained", at: "2026-12-29" }));
  project.layers = [base, ...Array.from({ length: 30 }, (_, i) => ({ ...clone(original), id: `layer-${i+1}`, name: `Layer ${i+1}` }))];
  project.comments = Array.from({ length: 501 }, (_, i) => ({ id: `comment-${i}`, text: "review", author: "tester", featureId: null, at: "2026-12-29" }));
  project.history = Array.from({ length: 101 }, (_, i) => ({ id: `history-${i}`, at: "2026-12-29", summary: "retained" }));
  validateProject(project);
});

test("shared project validation bounds geometry, source rights, duplicate layer names, and form configuration", () => {
  const doc = demoState().project;
  validateProject(doc);
  const bad = clone(doc);
  bad.layers.push({ ...clone(bad.layers[0]), id: "different" });
  assert.throws(() => validateProject(bad));
  const badRights = clone(doc);
  (badRights.layers[0].source as { rights: string }).rights = "approved";
  assert.throws(() => validateProject(badRights));
  assert.deepEqual(geometryErrors({ type: "Point", coordinates: [NaN, 1] }), [
    "Invalid, unclosed, nonfinite, or out-of-range geometry coordinates.",
  ]);
  const badForm = clone(doc);
  badForm.fieldForm = { extraLabel: "", extraRequired: true };
  assert.throws(() => validateProject(badForm));
  const roundTrip: unknown = JSON.parse(projectBundle(doc));
  validateProject(roundTrip);
});

test("three-way merge keeps independent feature edits and makes same-value conflicts explicit", () => {
  const base = demoState().project,
    local = clone(base),
    remote = clone(base);
  local.layers[0].features[0].properties.local_note = "local";
  remote.layers[0].features[1].properties.shared_note = "remote";
  const combined = mergeProjects(base, local, remote);
  assert.equal(combined.conflicts.length, 0);
  assert.equal(
    combined.project.layers[0].features.find(
      (f) => f.id === local.layers[0].features[0].id,
    )?.properties.local_note,
    "local",
  );
  assert.equal(
    combined.project.layers[0].features.find(
      (f) => f.id === remote.layers[0].features[1].id,
    )?.properties.shared_note,
    "remote",
  );
  local.name = "Local name";
  remote.name = "Shared name";
  const conflict = mergeProjects(base, local, remote);
  assert.equal(conflict.conflicts.length, 1);
  assert.equal(conflict.conflicts[0].path, "project/name");
  const resolved = mergeProjects(base, local, remote, {
    "project/name": "remote",
  });
  assert.equal(resolved.project.name, "Shared name");
  assert.equal(resolved.conflicts.length, 0);
});

test("merge handles deletion against edits and treats geometry arrays atomically", () => {
  const base = demoState().project,
    local = clone(base),
    remote = clone(base);
  const deleted = local.layers[0].features.shift()!;
  remote.layers[0].features[0].properties.name = "Remote edit";
  const conflict = mergeProjects(base, local, remote);
  assert.equal(conflict.conflicts.length, 1);
  assert.ok(
    conflict.conflicts[0].path.endsWith(encodeURIComponent(deleted.id)),
  );
  const chosen = mergeProjects(base, local, remote, {
    [conflict.conflicts[0].path]: "remote",
  });
  assert.equal(
    chosen.project.layers[0].features.find((f) => f.id === deleted.id)
      ?.properties.name,
    "Remote edit",
  );
  const a = clone(base),
    b = clone(base);
  a.layers[0].features[0].geometry.coordinates = [1, 2];
  b.layers[0].features[0].geometry.coordinates = [3, 4];
  assert.ok(
    mergeProjects(base, a, b).conflicts[0].path.endsWith("coordinates"),
  );
});

test("server acknowledgement removes only sent operations and retains edits made afterwards", () => {
  const initial = demoState(),
    sent = change(initial, "first", (p) => {
      p.name = "First";
    }),
    later = change(sent, "later", (p) => {
      p.name = "Later";
    });
  const ack = acknowledge(
    later,
    sent.revision,
    sent.outbox.map((o) => o.id),
    1,
    sent.project,
  );
  assert.equal(ack.project.name, "Later");
  assert.equal(ack.base?.name, "First");
  assert.equal(ack.outbox.length, 1);
  assert.equal(ack.outbox[0].summary, "later");
  assert.throws(() =>
    acknowledge({ ...ack, remoteRevision: 2 }, 1, [], 1, sent.project),
  );
});

test("CSV preserves lineage and neutralizes formula-like attribute values", () => {
  const layer = makeLayer("Example", [point("p", 0, 0)]);
  layer.features[0].properties.name = '=HYPERLINK("bad")';
  const csv = layerCSV(layer);
  assert.match(csv, /rights_status,publication_authorized/);
  assert.ok(csv.includes("'=HYPERLINK"));
  assert.ok(csv.endsWith("unreviewed,false"));
});

test("CSV prep preserves selected header spelling, reports rejected rows, and accepts rows beyond the former ceiling", () => {
  const csv = "Site Name,longitude,latitude\nTest,0,0\nInvalid,,1\n";
  assert.equal(
    prepare(csv, "file.csv", { ...DEFAULT_PREP, normalize: false }).layer,
    null,
  );
  const p = prepare(csv, "file.csv", {
    ...DEFAULT_PREP,
    normalize: false,
    dropInvalid: true,
  });
  assert.equal(p.inputCount, 2);
  assert.equal(p.rejected, 1);
  assert.equal(p.layer?.features[0].properties["Site Name"], "Test");
  const large = prepare(
    "name,lon,lat\n" +
      Array.from({ length: 2001 }, (_, i) => `p${i},0,0`).join("\n"),
    "large.csv",
    { ...DEFAULT_PREP, dropInvalid: true },
  );
  assert.equal(large.layer?.features.length, 2001);
});

test("restoring a prior document retains the existing audit trail", () => {
  const a = demoState(),
    b = change(a, "First edit", (p) => {
      p.name = "One";
    }),
    c = change(b, "Second edit", (p) => {
      p.name = "Two";
    });
  const restored = change(c, "Restored prior document", (p) =>
    Object.assign(p, clone(b.project)),
  );
  assert.equal(restored.project.name, "One");
  assert.deepEqual(
    restored.project.history.map((h) => h.summary),
    ["First edit", "Second edit", "Restored prior document"],
  );
});

test("query operators and thresholds come from grammar captures, not layer names", () => {
  const sites = makeLayer("Sites 500 m", [
    point("near", 0.007, 0),
    point("far", 0.02, 0),
  ]);
  const facilities = makeLayer("Facilities 2 km", [point("facility", 0, 0)]);
  assert.deepEqual(
    answerProject("Show Sites 500 m within 1000 m of Facilities 2 km", [
      sites,
      facilities,
    ]).rows.map((r) => r.id),
    ["near"],
  );
  assert.deepEqual(
    answerProject("Show Sites 500 m beyond 1 km of Facilities 2 km", [
      sites,
      facilities,
    ]).rows.map((r) => r.id),
    ["far"],
  );
  for (const name of ["Beyond sites", "Within sites", "Farthest sites"]) {
    const named = { ...sites, name };
    assert.deepEqual(
      answerProject(`Show ${name} within 1000 m of Facilities 2 km`, [
        named,
        facilities,
      ]).rows.map((r) => r.id),
      ["near"],
    );
    assert.equal(
      answerProject(`Rank ${name} nearest to Facilities 2 km`, [
        named,
        facilities,
      ]).rows[0].id,
      "near",
    );
    assert.equal(
      answerProject(`Rank ${name} farthest from Facilities 2 km`, [
        named,
        facilities,
      ]).rows[0].id,
      "far",
    );
  }
});

test("fractional demand normalization preserves scores under a common change of units", () => {
  const fractional = makeLayer("Fractional", [
    point("low", 0.02, 0, 0.1),
    point("high", 0.03, 0, 0.2),
  ]);
  const whole = clone(fractional);
  whole.features.forEach((f) => {
    f.properties.demand = Number(f.properties.demand) * 10;
  });
  const a = coverage(fractional, supply, 1000, "demand", 0, 1),
    b = coverage(whole, supply, 1000, "demand", 0, 1);
  assert.deepEqual(
    a.rows.map((r) => r.value),
    [100, 50],
  );
  assert.deepEqual(
    a.rows.map((r) => r.value),
    b.rows.map((r) => r.value),
  );
  const mixed = coverage(fractional, supply, 1000, "demand", 2, 3),
    same = coverage(whole, supply, 1000, "demand", 2, 3);
  assert.deepEqual(
    mixed.rows.map((r) => r.value),
    same.rows.map((r) => r.value),
  );
  const zero = clone(fractional);
  zero.features.forEach((f) => {
    f.properties.demand = 0;
  });
  assert.deepEqual(
    coverage(zero, supply, 1000, "demand", 0, 1).rows.map((r) => r.value),
    [0, 0],
  );
  assert.ok(
    coverage(fractional, supply, 1000, "demand", 1e308, 0).rows.every((r) =>
      Number.isFinite(r.value),
    ),
  );
  assert.throws(() =>
    coverage(fractional, supply, 1000, "demand", 1e308, 1e308),
  );
});

test("independent same-name imports reach explicit merge resolution without losing either dataset", () => {
  const base = demoState().project,
    local = clone(base),
    remote = clone(base);
  const left = makeLayer("Imported sites", [point("local-site", 1, 1)]),
    right = makeLayer("imported SITES", [point("remote-site", 2, 2)]);
  local.layers.push(left);
  remote.layers.push(right);
  const preview = mergeProjects(base, local, remote);
  assert.equal(preview.conflicts.length, 1);
  assert.equal(preview.conflicts[0].kind, "layer_name");
  validateProject(preview.project);
  for (const choice of ["local", "remote"] as const) {
    const merged = mergeProjects(base, local, remote, {
      [preview.conflicts[0].path]: choice,
    });
    assert.equal(merged.conflicts.length, 0);
    validateProject(merged.project);
    assert.equal(
      merged.project.layers.find((l) => l.id === left.id)?.features[0].id,
      "local-site",
    );
    assert.equal(
      merged.project.layers.find((l) => l.id === right.id)?.features[0].id,
      "remote-site",
    );
    const keeper = choice === "local" ? left : right,
      other = choice === "local" ? right : left;
    assert.equal(
      merged.project.layers.find((l) => l.id === keeper.id)?.name,
      keeper.name,
    );
    assert.equal(
      merged.project.layers.find((l) => l.id === other.id)?.name,
      `${other.name} 2`,
    );
  }
  const occupied = makeLayer("Imported sites 2", []);
  local.layers.push(occupied);
  const reserved = mergeProjects(base, local, remote, {
    [preview.conflicts[0].path]: "local",
  });
  assert.equal(
    reserved.project.layers.find((l) => l.id === right.id)?.name,
    "imported SITES 3",
  );
  assert.equal(
    local.layers.find((l) => l.id === left.id)?.name,
    "Imported sites",
  );
  assert.equal(
    remote.layers.find((l) => l.id === right.id)?.name,
    "imported SITES",
  );
});

test("large accepted map projects render bounded frames and round-trip compact backup files", async () => {
  const { mapFrame } = await import("../src/lib/observatory/view.js");
  const doc = demoState().project;
  doc.layers = Array.from({ length: 10 }, (_, i) =>
    makeLayer(
      `Lines ${i}`,
      Array.from({ length: 2 }, (_, j) => ({
        type: "Feature" as const,
        id: `line-${j}`,
        properties: { name: `line ${j}` },
        geometry: {
          type: "LineString",
          coordinates: Array.from({ length: 15000 }, (_, n) =>
            n === 0 ? [-72, 40] : n === 14999 ? [-70, 42] : [-71, 41],
          ),
        },
      })),
    ),
  );
  validateProject(doc);
  const frame = mapFrame(doc.layers);
  assert.equal(frame.cx, -71);
  assert.equal(frame.cy, 41);
  assert.ok(Number.isFinite(frame.scale) && frame.scale > 0);
  const bundle = projectBundle(doc);
  assert.ok(Buffer.byteLength(bundle) <= 8_000_000);
  assert.ok(Buffer.byteLength(JSON.stringify(doc, null, 2)) > 8_000_000);
  const restored: unknown = JSON.parse(bundle);
  validateProject(restored);
  assert.deepEqual(restored, doc);
  const empty = mapFrame([]);
  assert.ok(Number.isFinite(empty.scale));
});

test("count preserves subject and target roles when both layers mix geometry types", () => {
  const zone: Feature = {
    type: "Feature",
    id: "zone",
    properties: { name: "Zone" },
    geometry: {
      type: "Polygon",
      coordinates: [
        [
          [-1, -1],
          [1, -1],
          [1, 1],
          [-1, 1],
          [-1, -1],
        ],
      ],
    },
  };
  const subject = makeLayer("People", [
    point("person", 0, 0),
    { ...clone(zone), id: "subject-area" },
  ]);
  const target = makeLayer("Zones", [zone, point("target-point", 5, 5)]);
  const counted = answerProject("Count People in Zones", [subject, target]);
  assert.deepEqual(
    counted.rows.map((r) => [r.id, r.value]),
    [["zone", 1]],
  );
  const reversed = answerProject("Count Zones in People", [subject, target]);
  assert.deepEqual(
    reversed.rows.map((r) => [r.id, r.value]),
    [["subject-area", 0]],
  );
  assert.equal(subject.features.length, 2);
  assert.equal(target.features.length, 2);
  assert.ok(counted.methods.some((m) => m.includes("Other geometries")));
});

test("prep accepts output above the former browser size while preserving the shared 8 MB budget", () => {
  const f = point("large", 0, 0);
  f.properties.description = "x".repeat(2_100_000);
  const source = JSON.stringify({ type: "FeatureCollection", features: [f] });
  assert.equal(
    prepare(source, "large.geojson").layer?.features[0].properties
      .description,
    f.properties.description,
  );
  const prepared = prepare(
    source,
    "large.geojson",
    DEFAULT_PREP,
    "private-output",
  );
  assert.equal(
    prepared.layer?.features[0].properties.description,
    f.properties.description,
  );
  const project = demoState().project;
  project.layers.push(prepared.layer!);
  validateProject(project);
  assert.throws(
    () =>
      prepare(
        "x".repeat(8_000_001),
        "too-large.geojson",
        DEFAULT_PREP,
        "private-output",
      ),
    /8 MB/,
  );
});
