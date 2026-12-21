// Run with node --test tests/report.test.cjs. No browser or network required.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const reports = require("../web/replays.json");
const source = fs.readFileSync(require.resolve("../web/report.js"), "utf8");
const presentation = vm.runInNewContext(source + "\npresentation");

test("all saved results retain the failing or warning layer", () => {
  for (const report of Object.values(reports)) {
    const { rows, limited } = presentation(report);
    assert.equal(rows.length, 5);
    assert.equal(limited, false);
    const primary = rows.find(([label]) => label.replaceAll(" ", "") === report.verdict.layer);
    if (primary) assert.equal(primary[1], report.verdict.status);
  }
});

test("a successful response can have incomplete visibility", () => {
  const report = structuredClone(reports["Healthy connection"]);
  Object.assign(report.routing[0], {status:"partial", visibility:null});
  Object.assign(report.verdict, {layer:"IP/BGP", status:"degraded"});
  assert.equal(presentation(report).limited, true);
  assert.equal(presentation(report).rows[1][1], "partial");
  report.routing[0].warnings.push("RPKI invalid");
  assert.equal(presentation(report).limited, false);
  assert.equal(presentation(report).rows[1][1], "degraded");
});

test("incomplete routing never hides HTTP errors or an unobserved route", () => {
  const report = structuredClone(reports["Server error"]);
  report.routing[0].status = "partial";
  assert.equal(presentation(report).limited, false);
  assert.equal(presentation(report).rows[4][1], "failed");
  const missing = structuredClone(reports["Healthy connection"]);
  missing.routing[0].status = "no_route_observed";
  Object.assign(missing.verdict, {layer:"IP/BGP", status:"degraded"});
  assert.equal(presentation(missing).limited, false);
});

test("a missing host skips every later layer", () => {
  const {rows} = presentation(reports["Hostname missing"]);
  assert.ok(rows.slice(1).every(row => row[1] === "skipped"));
});
