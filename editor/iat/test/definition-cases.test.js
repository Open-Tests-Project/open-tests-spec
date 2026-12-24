// The cases every app must agree on: test files and study files to refuse,
// each with what is wrong with it, and files to accept.
//
// ../../../iat/cases/definition-cases.json describes its own format. A case
// passes when the problems found are the ones it lists, in any order.

import assert from "node:assert/strict";
import { describe, test } from "node:test";

import { readTestFile } from "../core/definition.js";
import { removeAt, setAt, valueAt } from "../test-support/json-pointer.js";
import { baseText, bytesFromHex, sharedJSON } from "../test-support/shared.js";

const shared = sharedJSON("cases/definition-cases.json");

/** One change of a case, applied to the file it starts from. */
function apply(document, change) {
  if ("copy" in change) {
    setAt(document, change.to, structuredClone(valueAt(document, change.copy)));
  } else if ("toBase64" in change) {
    // The base64 of some bytes and then so many zeros: a picture of a megabyte.
    const { hex, zeros } = change.toBase64;
    const bytes = bytesFromHex(hex, hex.length / 2 + zeros);
    setAt(document, change.set, Buffer.from(bytes).toString("base64"));
  } else if ("set" in change) {
    setAt(document, change.set, change.to);
  } else {
    removeAt(document, change.remove);
  }
}

/** The text of the file a case describes. */
function fileOf(item) {
  if ("text" in item) return item.text;
  const document = JSON.parse(baseText(item.base));
  for (const change of item.changes ?? []) apply(document, change);
  return JSON.stringify(document);
}

/** A problem as one text, its values in the order of their names, so that
 *  two lists of problems can be put in order and compared. */
function written(problem) {
  return JSON.stringify(Object.fromEntries(Object.entries(problem).sort(([a], [b]) => (a < b ? -1 : 1))));
}

describe("Shared cases of test files", () => {
  test("the file of cases is read", () => {
    assert.equal(shared.format, "open-tests/iat-definition-cases");
    assert.equal(shared.formatVersion, 1);
    assert.equal(shared.cases.length, 152);
    const names = new Set(shared.cases.map((item) => item.name));
    assert.equal(names.size, shared.cases.length, "two cases have the same name");
  });

  test("every code a case asks for is described", () => {
    for (const item of shared.cases) {
      for (const problem of item.problems) assert.ok(problem.code in shared.codes, `${item.name}: ${problem.code}`);
    }
  });

  for (const item of shared.cases) {
    test(item.name, () => {
      let found = readTestFile(fileOf(item), { reservedIDs: item.reserved ?? [] }).problems;
      // For a file that cannot be read only the code counts.
      if (item.problems.length === 1 && item.problems[0].code === "unreadable") {
        found = found.map(({ code }) => ({ code }));
      }
      assert.deepEqual(found.map(written).sort(), item.problems.map(written).sort());
    });
  }
});
