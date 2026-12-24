// The page's colours are those of the shared tokens file, and no others.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { cssFromTokens } from "../tools/tokens-css.js";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const tokens = JSON.parse(read("../../../design/open-tests.tokens.json"));

test("tokens.css is what the tokens file gives", () => {
  assert.equal(read("../tokens.css"), cssFromTokens(tokens),
    "run: node editor/iat/tools/tokens-css.js");
});

// The two tests below use a small document of their own, so that a value
// changed in the tokens file does not have to be changed here.
const colour = (hex, alpha) => ({ $value: { colorSpace: "srgb", components: [0.2, 0.4, 0.6], hex, ...(alpha === undefined ? {} : { alpha }) } });
const small = {
  instrument: { $type: "color", page: colour("#ffffff"), line: colour("#336699", 0.75) },
  project: { $type: "color", iat: { mark: colour("#003f4a"), accent: { light: colour("#037084"), dark: colour("#4dc5d9") } } },
};

test("a role that follows the device is one property with a dark value", () => {
  const [light, dark] = cssFromTokens(small).split("@media (prefers-color-scheme: dark)");
  assert.match(light, /--project-iat-accent: #037084;/);
  assert.match(dark, /--project-iat-accent: #4dc5d9;/);
  assert.match(light, /--project-iat-mark: #003f4a;/);
  assert.doesNotMatch(dark, /--project-iat-mark/, "a role with one value is not repeated");
});

test("the instrument is light on every device", () => {
  const [, dark] = cssFromTokens(tokens).split("@media (prefers-color-scheme: dark)");
  assert.doesNotMatch(dark, /--instrument-/);
});

test("a colour that is not opaque keeps its alpha", () => {
  assert.match(cssFromTokens(small), /--instrument-line: rgb\(51 102 153 \/ 0\.75\);/);
});

test("the page's accent is a colour the tokens file has", () => {
  assert.match(read("../style.css"), /--accent: var\(--project-iat-accent\);/);
  assert.match(cssFromTokens(tokens), /--project-iat-accent: /);
});

test("no stylesheet of the page writes a colour of its own", () => {
  for (const file of ["../style.css"]) {
    let css;
    try { css = read(file); } catch { continue; }
    const own = css.match(/#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(/g) ?? [];
    assert.deepEqual(own, [], `${file} names colours outside the tokens`);
  }
});
