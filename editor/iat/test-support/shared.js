// The shared, language-neutral files of ../../../iat, read from the disk for
// the tests: the cases, the tests and examples a case starts from, and the
// blank tests. The code under test never reads a file itself.

import { readFileSync } from "node:fs";

const IAT = new URL("../../../iat/", import.meta.url);

/** The text of a file of ../../../iat. */
export function sharedText(path) {
  return readFileSync(new URL(path, IAT), "utf8");
}

/** A JSON file of ../../../iat. */
export function sharedJSON(path) {
  return JSON.parse(sharedText(path));
}

/** The text of the file a case starts from: a test of iat/definitions by its
 *  id ("gender-career"), or an example by its place ("examples/coffee-tea"). */
export function baseText(name) {
  return sharedText(name.startsWith("examples/") ? `${name}.json` : `definitions/${name}.json`);
}

/** The blank tests, as the editor's core takes them. */
export function templates() {
  return {
    "standard": sharedJSON("templates/standard.json"),
    "single-target": sharedJSON("templates/single-target.json"),
  };
}

/** Bytes written in hexadecimal ("89504e47"), followed by zeros up to `count` bytes in all. */
export function bytesFromHex(hex, count = 0) {
  const start = Buffer.from(hex, "hex");
  if (start.length * 2 !== hex.length) throw new Error(`not hexadecimal: ${hex}`);
  const bytes = new Uint8Array(Math.max(start.length, count));
  bytes.set(start);
  return bytes;
}
