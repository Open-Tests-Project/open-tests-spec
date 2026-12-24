// The cases every editor must agree on: a test being written, what is done
// to it, and what it has to be afterwards.
//
// ../../../iat/cases/draft-cases.json describes its own format. A case passes
// when every step answers as the case says, and afterwards the id, the
// issues in their order, whether the test is ready, and the file are the
// ones the case gives. The file is compared as JSON values.

import assert from "node:assert/strict";
import { describe, test } from "node:test";

import { readTestFile } from "../core/definition.js";
import { TestDraft, slug, wordsIn } from "../core/draft.js";
import { isThere, valueAt } from "../test-support/json-pointer.js";
import { baseText, bytesFromHex, sharedJSON, templates as readTemplates } from "../test-support/shared.js";

const shared = sharedJSON("cases/draft-cases.json");
const templates = readTemplates();

/** The test a copy or a change starts from, read as a page would read it. */
function baseDefinition(name) {
  const read = readTestFile(baseText(name));
  assert.deepEqual(read.problems, [], `the base ${name} is refused`);
  return read.definition;
}

function start({ new: kind, language, copyOf, suffix, editing, takenIDs = [] }) {
  if (kind !== undefined) return TestDraft.blank(kind, language, { templates, takenIDs });
  if (copyOf !== undefined) return TestDraft.copyOf(baseDefinition(copyOf), { templates, suffix, takenIDs });
  const draft = TestDraft.editing(baseDefinition(editing), { templates });
  draft.takenIDs = takenIDs;
  return draft;
}

/** The file of an "addPicture" step: whole in base64, or its first bytes in
 *  hexadecimal followed by zeros up to a number of bytes. */
function pictureFile(file) {
  if ("base64" in file) return new Uint8Array(Buffer.from(file.base64, "base64"));
  return bytesFromHex(file.hex, file.bytes);
}

/** How each step of the cases is carried out. A step that gives an answer
 *  (yes, no or a name) returns it; "no" is false, as the cases write it. */
const STEPS = {
  setName: (draft, step) => draft.setName(step.setName, step.language),
  setID: (draft, step) => draft.setID(step.setID),
  setVersion: (draft, step) => draft.setVersion(step.setVersion),
  setLicense: (draft, step) => draft.setLicense(step.setLicense),
  setSources: (draft, step) => draft.setSources(step.setSources),
  setLabel: (draft, step) => draft.setLabel(step.setLabel, step.category, step.language),
  setWords: (draft, step) => draft.setWords(step.setWords, step.category, step.language),
  setReference: (draft, step) => draft.setReference(step.setReference.target, step.setReference.attribute),
  setText: (draft, step) => draft.setText(step.setText, step.field, step.language),
  setAbout: (draft, step) => draft.setAbout(step.setAbout, step.language),
  setInstructions: (draft, step) => draft.setInstructions(step.setInstructions, step.block, step.language),
  setResultText: (draft, step) => draft.setResultText(step.setResultText, step.band, step.language),
  writeResultTexts: (draft, step) => draft.writeResultTexts(step.writeResultTexts),
  addLanguage: (draft, step) => draft.addLanguage(step.addLanguage),
  removeLanguage: (draft, step) => draft.removeLanguage(step.removeLanguage),
  setTakenIDs: (draft, step) => { draft.takenIDs = step.setTakenIDs; },
  addPicture: (draft, step) => {
    const file = pictureFile(step.file);
    assert.equal(draft.pictureRefusal(file) ?? undefined, step.why, `why: ${JSON.stringify(step).slice(0, 200)}`);
    return draft.addPicture(file, step.addPicture, step.category) ?? false;
  },
  removePicture: (draft, step) => draft.removePicture(step.removePicture),
  renamePicture: (draft, step) => draft.renamePicture(step.renamePicture, step.to) ?? false,
  setPictureDescription: (draft, step) =>
    draft.setPictureDescription(step.setPictureDescription, step.picture, step.language),
};

function carryOut(step, draft) {
  const names = Object.keys(step).filter((key) => key in STEPS);
  assert.equal(names.length, 1, `not one step: ${JSON.stringify(step).slice(0, 200)}`);
  return STEPS[names[0]](draft, step);
}

describe("Shared cases of a test being written", () => {
  test("the file of cases is read", () => {
    assert.equal(shared.format, "open-tests/iat-draft-cases");
    assert.equal(shared.formatVersion, 1);
    assert.equal(shared.cases.length, 77);
    const names = new Set(shared.cases.map((item) => item.name));
    assert.equal(names.size, shared.cases.length, "two cases have the same name");
  });

  test("the steps are those of the shared file", () => {
    assert.deepEqual(Object.keys(STEPS).sort(), Object.keys(shared.steps).sort());
  });

  for (const item of shared.cases) {
    test(item.name, () => {
      const draft = start(item.start);
      (item.steps ?? []).forEach((step, index) => {
        const answer = carryOut(step, draft);
        assert.deepEqual(answer, step.gives, `step ${index + 1}: ${JSON.stringify(step).slice(0, 200)}`);
      });

      assert.equal(draft.id, item.id);
      const issues = draft.issues();
      for (const { code } of issues) assert.ok(code in shared.issues, `the issue ${code} is not described`);
      assert.deepEqual(issues, item.issues, "the issues, in their order");
      assert.equal(draft.isReady(), item.ready);

      // The file as another program would read it.
      const file = JSON.parse(draft.fileText());
      for (const [pointer, expected] of Object.entries(item.values ?? {})) {
        assert.ok(isThere(file, pointer), `${pointer} is not there`);
        assert.deepEqual(valueAt(file, pointer), expected, pointer);
      }
      for (const pointer of item.absent ?? []) {
        assert.ok(!isThere(file, pointer), `${pointer} should not be there`);
      }
      if ("file" in item) assert.deepEqual(file, item.file, "the whole file");
    });
  }
});

describe("The id a name gives", () => {
  for (const { text, slug: expected } of shared.slugs) {
    test(`“${text}” gives “${expected}”`, () => assert.equal(slug(text), expected));
  }
});

describe("The words of a typed list", () => {
  for (const { text, words } of shared.words) {
    test(`${JSON.stringify(text)} gives ${JSON.stringify(words)}`, () => assert.deepEqual(wordsIn(text), words));
  }
});
