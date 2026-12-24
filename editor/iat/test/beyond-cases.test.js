// What the shared cases say in words but have no case for, and what the
// page relies on beyond them: the 10 MB limit, a picture the device cannot
// draw, files given as bytes, and a core that runs in a browser.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { describe, test } from "node:test";

import { base64ByteCount, base64FromBytes, bytesFromBase64 } from "../core/base64.js";
import { MAX_FILE_BYTES, fileText, problemsOf, readTestFile } from "../core/definition.js";
import { TestDraft, slug } from "../core/draft.js";
import { baseText, bytesFromHex, templates as readTemplates } from "../test-support/shared.js";

const templates = readTemplates();

describe("Reading a file, beyond the cases", () => {
  test("a file of 10 MB is read, and one byte more is too large", () => {
    const text = baseText("gender-career");
    const padded = text + " ".repeat(MAX_FILE_BYTES - Buffer.byteLength(text));
    assert.deepEqual(readTestFile(padded).problems, []);
    assert.deepEqual(readTestFile(padded + " ").problems, [{ code: "tooLarge", bytes: MAX_FILE_BYTES + 1 }]);
  });

  test("the size of a file is counted in bytes, not in characters", () => {
    const text = baseText("gender-career");
    const padded = text + "è".repeat((MAX_FILE_BYTES - Buffer.byteLength(text)) / 2 + 1);
    assert.equal(readTestFile(padded).problems[0].code, "tooLarge");
  });

  test("a file may be given as its bytes, with or without a mark at its start", () => {
    const bytes = readFileSync(new URL("../../../iat/examples/coffee-tea.json", import.meta.url));
    assert.deepEqual(readTestFile(new Uint8Array(bytes)).problems, []);
    const marked = new Uint8Array([0xef, 0xbb, 0xbf, ...bytes]);
    assert.deepEqual(readTestFile(marked).problems, []);
    assert.deepEqual(readTestFile("\uFEFF" + bytes.toString("utf8")).problems, []);
    assert.equal(readTestFile(new Uint8Array([0xff, 0xfe, 0x7b, 0x7d])).problems[0].code, "unreadable");
  });

  test("a study file gives its settings, and a test file gives none", () => {
    const study = readTestFile(baseText("examples/coffee-tea-study"));
    const settings = { name: "Coffee and tea, pilot", showScoreToParticipant: false, pairingOrder: "referenceFirst" };
    assert.deepEqual(study.study, settings);
    assert.equal(study.definition.id, "example-coffee-tea-study");
    assert.equal(readTestFile(baseText("examples/coffee-tea")).study, undefined);
  });

  test("the test that is read holds only what the format names, and no nulls", () => {
    const file = JSON.parse(baseText("gender-career"));
    file.comment = "Written for a pilot study.";
    file.reference.note = null;
    file.pictures = null;
    const { definition } = readTestFile(JSON.stringify(file));
    assert.ok(!("comment" in definition) && !("pictures" in definition) && !("note" in definition.reference));
  });

  test("a refused file gives no test", () => {
    const file = JSON.parse(baseText("gender-career"));
    file.blocks[2].trials = 22;
    const read = readTestFile(JSON.stringify(file));
    assert.deepEqual(read, { problems: [{ code: "unevenTrials", block: 3 }] });
  });

  test("a version with a fraction is unreadable when it would round to one that is read", () => {
    const file = JSON.parse(baseText("gender-career"));
    assert.equal(readTestFile(JSON.stringify({ ...file, formatVersion: 1.5 })).problems[0].code, "unreadable");
    assert.deepEqual(readTestFile(JSON.stringify({ ...file, formatVersion: 3.5 })).problems,
      [{ code: "unsupportedVersion", format: "open-tests/iat-definition", version: 3 }]);
    const versionless = { ...file };
    delete versionless.formatVersion;
    assert.deepEqual(readTestFile(JSON.stringify(versionless)).problems,
      [{ code: "unsupportedVersion", format: "open-tests/iat-definition", version: 0 }]);
  });
});

describe("Pictures, beyond the cases", () => {
  const shapes = readTestFile(baseText("examples/shapes-pictures")).definition;

  test("a picture the device cannot draw is unreadablePicture", () => {
    const asked = [];
    const canShow = (bytes) => {
      asked.push(bytes.length);
      return bytes.length !== asked[0]; // refuses the first picture and any other of its size
    };
    const problems = problemsOf(shapes, { canShow });
    assert.equal(asked.length, 10);
    assert.ok(problems.length >= 1);
    for (const problem of problems) {
      assert.equal(problem.code, "unreadablePicture");
      assert.ok(problem.picture in shapes.pictures);
    }
    assert.deepEqual(problemsOf(shapes), []);
  });

  test("a picture that breaks a rule of the format is not shown to the device", () => {
    const broken = structuredClone(shapes);
    broken.pictures.circle.type = "image/jpeg";
    broken.pictures.oval.data = Buffer.from(bytesFromHex("89504e470d0a1a0a", 1_048_577)).toString("base64");
    let asked = 0;
    const problems = problemsOf(broken, { canShow: () => { asked += 1; return true; } });
    assert.equal(asked, 8);
    assert.deepEqual(problems, [
      { code: "invalidPicture", picture: "circle" },
      { code: "pictureTooLarge", picture: "oval" },
    ]);
  });

  test("base64 is written and read as Node writes and reads it", () => {
    for (const length of [0, 1, 2, 3, 4, 5, 1000, 1_048_576]) {
      const bytes = new Uint8Array(length).map((_, index) => (index * 151 + 7) % 256);
      const text = Buffer.from(bytes).toString("base64");
      assert.equal(base64FromBytes(bytes), text);
      assert.deepEqual(Buffer.from(bytesFromBase64(text)), Buffer.from(bytes));
      assert.equal(base64ByteCount(text), length);
    }
  });

  test("what is not base64 as the format asks for it has no bytes", () => {
    for (const text of ["iVBORw0KGgo", "iVBO Rw0=", "iVBORw0K\n", "_9j_4A==", "iV==ORw0", "iVB=ORw0", "====", "A===", "é===", "=AAA"]) {
      assert.equal(bytesFromBase64(text), null, text);
      assert.equal(base64ByteCount(text), -1, text);
    }
  });

  test("megabytes of pictures are checked in a moment", () => {
    const draft = TestDraft.editing(shapes, { templates });
    for (const name of ["a", "b", "c", "d", "e"]) {
      assert.equal(draft.addPicture(bytesFromHex("89504e470d0a1a0a", 1_048_576), name, 1), name);
    }
    const started = performance.now();
    assert.equal(draft.isReady(), true);
    assert.equal(draft.pictureRefusal(bytesFromHex("ffd8ff", 1_048_576)), "tooManyPictures");
    // Generous, for a slow machine: it is a few hundredths of a second.
    assert.ok(performance.now() - started < 1000, `it took ${Math.round(performance.now() - started)} ms`);
  });
});

describe("The editor, beyond the cases", () => {
  test("a draft does not change the test it was started from", () => {
    const source = readTestFile(baseText("examples/shapes-pictures")).definition;
    const before = JSON.stringify(source);
    for (const draft of [TestDraft.copyOf(source, { templates }), TestDraft.editing(source, { templates })]) {
      draft.setLabel("Curved", 1, "en");
      draft.removePicture("ring");
      draft.setWords(["Joy"], 3, "en");
      draft.removeLanguage("it");
    }
    assert.equal(JSON.stringify(source), before);
  });

  test("a picture or a language may be called as something every JavaScript object has", () => {
    const draft = TestDraft.blank("standard", "en", { templates });
    assert.equal(draft.addPicture(bytesFromHex("ffd8ff", 16), "Constructor", 1), "constructor");
    assert.equal(draft.removePicture("constructor"), true);
    assert.equal(draft.removePicture("constructor"), false);
    draft.setName("Tea", "constructor");
    draft.setText("Go", "start", "__proto__");
    assert.deepEqual(Object.keys(draft.definition.name), ["en"]);
    assert.equal(draft.removeLanguage("toString"), false);
  });

  test("the file is written with its fields in the order of their names, and ends with a line break", () => {
    const text = TestDraft.editing(readTestFile(baseText("examples/coffee-tea")).definition, { templates }).fileText();
    const top = Object.keys(JSON.parse(text));
    assert.deepEqual(top, [...top].sort());
    assert.ok(text.endsWith("}\n"));
    assert.equal(fileText(JSON.parse(text)), text);
    assert.deepEqual(readTestFile(text).problems, []);
  });

  test("an id stops at the letter that brings it to 56 characters, or to 57 after a gap", () => {
    assert.equal(slug("a".repeat(60)).length, 56);
    assert.equal(slug("a".repeat(55) + " b c"), "a".repeat(55) + "-b");
  });
});

describe("The core runs in a browser", () => {
  const core = new URL("../core/", import.meta.url);
  for (const name of readdirSync(core)) {
    test(`${name} uses nothing that only Node has`, () => {
      const source = readFileSync(new URL(name, core), "utf8");
      assert.doesNotMatch(source, /from "node:|require\(|\bprocess\.|\bBuffer\b|__dirname/);
      for (const [, from] of source.matchAll(/^(?:import|export) [^;]*? from "([^"]+)";/gms)) {
        assert.match(from, /^\.\/[a-z0-9-]+\.js$/, `import of ${from}`);
      }
    });
  }
});

test("a space is a tab, a Zs character or a zero-width space; a line break is one of seven", async () => {
  const { isBlank, trimmed, wordsIn } = await import("../core/text.js");
  for (const space of ["\t", " ", "\u00A0", "\u3000", "\u200B"]) {
    assert.equal(isBlank(space), true);
    assert.equal(trimmed(`${space}a${space}`), "a");
    assert.deepEqual(wordsIn(`${space}a${space},b`), ["a", "b"]);
  }
  for (const lineBreak of ["\n", "\u000B", "\f", "\r", "\u0085", "\u2028", "\u2029"]) {
    assert.equal(isBlank(lineBreak), true);
    assert.deepEqual(wordsIn(`a${lineBreak}b`), ["a", "b"]);
  }
  // Not spaces: a word made of one of these is a word.
  for (const other of ["\u001F", "\uFEFF"]) {
    assert.equal(isBlank(other), false);
    assert.deepEqual(wordsIn(`a${other}b`), [`a${other}b`]);
  }
});
