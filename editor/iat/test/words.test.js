// The page has a sentence for everything the cores can say.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { bandRange, issueSentence, problemSentence } from "../words.js";

const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf8"));
const definitionCases = read("../../../iat/cases/definition-cases.json");
const draftCases = read("../../../iat/cases/draft-cases.json");
const blank = read("../../../iat/templates/standard.json").definition;

test("every problem code of a file has a sentence of its own", () => {
  for (const code of [...Object.keys(definitionCases.codes), "tooLarge"]) {
    const sentence = problemSentence({ code, categories: ["a", "b"], pair: [3, 6], language: "en" });
    assert.notEqual(sentence, code, `no sentence for ${code}`);
  }
});

test("every issue code of an editor has a sentence and a field", () => {
  for (const code of Object.keys(draftCases.issues)) {
    const issue = { code, language: "en", category: 1, categories: [1, 2], word: "rose", picture: "apple" };
    const { text, field } = issueSentence(issue, blank, "en");
    assert.notEqual(text, code, `no sentence for ${code}`);
    assert.ok(field, `no field for ${code}`);
  }
});

test("the bands are named by the ranges the description of the scoring gives", () => {
  const ranges = [0, 1, 2, 3, 4, 5, 6].map((band) => bandRange([0.15, 0.35, 0.65], band));
  assert.deepEqual(ranges, [
    "D of 0.65 or more",
    "D from 0.35 to under 0.65",
    "D from 0.15 to under 0.35",
    "D from −0.15 to under 0.15",
    "D from −0.35 to under −0.15",
    "D from −0.65 to under −0.35",
    "D under −0.65",
  ]);
});
