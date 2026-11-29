import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { methods, route, sandbox } from "./model.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const bindings = JSON.parse(
  execFileSync("python3", ["website/check_markup.py", "--selftest"], {
    cwd: root,
    encoding: "utf8",
  }),
);
const read = (name) =>
  JSON.parse(fs.readFileSync(path.join(root, name), "utf8"));
const original = read("inputs/cases.json");
const projected = new Map();
for (let chunk = 0; chunk < 42; chunk++) {
  const data = read(
    `website/dist/data/cases-${String(chunk).padStart(2, "0")}.json`,
  );
  assert.equal(data.schema, "risk-router/cases-v1");
  for (const row of data.rows) {
    assert(!projected.has(row.id));
    projected.set(row.id, row);
  }
}
assert.equal(projected.size, 2636);
for (const source of original) {
  const row = projected.get(source.id);
  assert.deepEqual(row.factors, source.factors);
  for (const name of ["cheap", "expensive"])
    for (const key of ["artifact", "runtime", "trusted"])
      assert.deepEqual(row.tiers[name][key], source.tiers[name][key]);
}
let checked = 0;
const stream = readline.createInterface({
  input: fs.createReadStream(path.join(root, "results/study/routing.jsonl")),
  crlfDelay: Infinity,
});
for await (const line of stream) {
  const record = JSON.parse(line);
  if (record.status !== "complete") continue;
  const row = projected.get(record.id);
  assert.deepEqual(row.results[record.method], record.result);
  assert.equal(route(row.tiers, record.method), record.result.tier);
  checked++;
}
assert.equal(checked, 28996);
for (const row of projected.values())
  assert.deepEqual(Object.keys(row.results).sort(), [...methods].sort());
let scenarios = 0;
for (const bound of [0, 0.2, 0.3, 0.30000000000000004, 0.4, 1]) {
  for (let bits = 0; bits < 64; bits++) {
    const flags = Array.from({ length: 6 }, (_, index) =>
      Boolean(bits & (1 << index)),
    );
    const value = {
      bound,
      requireSupport: flags[0],
      supportPresent: flags[1],
      requireAgreement: flags[2],
      agreementPresent: flags[3],
      snapshotMatches: flags[4],
      expensiveReady: flags[5],
    };
    const combined = sandbox(value, "contract");
    const strict = sandbox(value, "strict_manifest");
    const cheapAllowed =
      bound <= 0.3 &&
      (!value.requireSupport || value.supportPresent) &&
      (!value.requireAgreement || value.agreementPresent) &&
      value.snapshotMatches;
    assert.equal(
      combined.tier,
      cheapAllowed ? "cheap" : value.expensiveReady ? "expensive" : "abstain",
    );
    assert.equal(strict.tier, combined.tier);
    assert.equal(sandbox(value, "native").tier, "cheap");
    scenarios++;
  }
}
for (const invalid of [NaN, Infinity, -0.1, 1.1, true, "0.2"])
  assert(sandbox({ bound: invalid }).error);
assert.throws(() => route({}, "unknown"), /Unknown method/);
console.log(
  JSON.stringify(
    {
      passed: true,
      markup_bindings: bindings,
      source_cases: original.length,
      native_route_records_compared: checked,
      authored_browser_scenarios: scenarios,
      new_native_or_model_calls: 0,
      scope:
        "Website projection and local what-if verification, separate from scientific validation",
    },
    null,
    2,
  ),
);
