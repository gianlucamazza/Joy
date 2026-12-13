/** Check the shared text rules in ECMAScript Unicode mode, not the full schema. */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const readJSON = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf8"));
const { pattern, not } = readJSON("../schemas/joy.intake.v1.json").$defs.text;
const nonblank = new RegExp(pattern, "u");
const invalid = new RegExp(not.pattern, "u");
const cases = readJSON("./intake_text_cases.json");
for (const [label, value, accepted] of cases) {
  assert.equal(nonblank.test(value) && !invalid.test(value), accepted, label);
}
console.log(cases.length + " intake text cases passed in ECMAScript Unicode mode");
