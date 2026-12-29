// What kind of value each field of a test file holds, and which fields must
// be there. This is the first thing asked of a file that is JSON: a file
// that fails here is "unreadable", and nothing else is said about it.
//
// The iOS app does this by reading the file into its own types; the lists
// below name the same fields with the same kinds. A field the format does
// not name is passed over, and an optional field may be missing or null.
//
// A kind is a function: it takes a value and the place it was found at, and
// gives back a tidy copy of the value, or throws WrongShape. The copy holds
// only the fields the format names, and no nulls.

import { member } from "./text.js";

/** A field is missing, or holds a value of the wrong kind. */
export class WrongShape extends Error {}

function refuse(place, what) {
  throw new WrongShape(`${place === "" ? "The file" : place} ${what}.`);
}

function isObject(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function text(value, place) {
  if (typeof value !== "string") refuse(place, "should be text");
  return value;
}

function number(value, place) {
  if (typeof value !== "number" || !Number.isFinite(value)) refuse(place, "should be a number");
  return value;
}

/** 20 and 20.0 are whole; 20.5 is refused, not rounded. */
function wholeNumber(value, place) {
  // Beyond 64 bits the iOS app cannot hold the number, and refuses it.
  if (typeof value !== "number" || !Number.isInteger(value) || Math.abs(value) >= 2 ** 63) {
    refuse(place, "should be a whole number");
  }
  return value;
}

function yesOrNo(value, place) {
  if (typeof value !== "boolean") refuse(place, "should be true or false");
  return value;
}

function oneOf(...allowed) {
  return (value, place) => {
    if (!allowed.includes(value)) refuse(place, `should be one of: ${allowed.join(", ")}`);
    return value;
  };
}

function listOf(kind) {
  return (value, place) => {
    if (!Array.isArray(value)) refuse(place, "should be a list");
    return value.map((item, index) => kind(item, `${place}, item ${index + 1}`));
  };
}

/** An object whose members all hold the same kind, under names of the
 *  file's own choosing: texts by language, pictures by name. */
function byName(kind) {
  return (value, place) => {
    if (!isObject(value)) refuse(place, "should be an object");
    const entries = Object.entries(value).map(([name, item]) => [name, kind(item, `${place}, “${name}”`)]);
    return Object.fromEntries(entries);
  };
}

/** Marks a field that may be missing or null; it is then left out of the copy. */
function optional(kind) {
  return { optional: kind };
}

/** An object with named fields, each of its own kind. */
function record(fields) {
  return (value, place) => {
    if (!isObject(value)) refuse(place, "should be an object");
    const copy = {};
    for (const [name, kind] of Object.entries(fields)) {
      const found = member(value, name);
      const at = place === "" ? `“${name}”` : `${place}, “${name}”`;
      if (kind.optional) {
        if (found != null) copy[name] = kind.optional(found, at);
      } else if (found === undefined) {
        refuse(at, "is missing");
      } else {
        copy[name] = kind(found, at);
      }
    }
    return copy;
  };
}

// The fields of a test file, of a study file and of a blank test

const textByLanguage = byName(text);

const category = record({
  id: text,
  role: oneOf("target", "attribute"),
  label: textByLanguage,
  stimuli: byName(listOf(text)),
  pictures: optional(listOf(text)),
});

const reference = record({
  target: text,
  attribute: text,
  note: optional(text),
});

const slot = oneOf("T1", "T2", "A1", "A2");

const block = record({
  left: listOf(slot),
  right: listOf(slot),
  trials: wholeNumber,
  proportions: optional(record({
    target: wholeNumber,
    pairedAttribute: wholeNumber,
    otherAttribute: wholeNumber,
  })),
});

const scoring = record({
  method: text,
  pairs: listOf(listOf(wholeNumber)),
  dropAboveMs: number,
  dropBelowMs: optional(number),
  pooling: optional(oneOf("perPair", "pooled")),
  fastBelowMs: number,
  maxFastProportion: number,
  standardDeviation: oneOf("population", "sample"),
  thresholds: listOf(number),
});

const texts = record({
  title: text,
  about: optional(text),
  testType: text,
  enterParticipantName: text,
  participantName: text,
  unknownParticipant: text,
  start: text,
  continue: text,
  left: text,
  right: text,
  or: text,
  yourScore: text,
  whichSuggests: text,
  notValid: text,
  moreInfo: text,
  instructions: listOf(text),
  interpretation: listOf(text),
});

const picture = record({
  type: text,
  data: text,
  description: optional(textByLanguage),
});

const definition = record({
  format: text,
  formatVersion: wholeNumber,
  id: text,
  version: text,
  name: textByLanguage,
  license: text,
  sources: listOf(text),
  defaultLanguage: text,
  categories: listOf(category),
  reference,
  counterbalancing: oneOf("randomSides", "randomPairingOrder", "fixed"),
  interTrialIntervalMs: wholeNumber,
  blocks: listOf(block),
  scoring,
  texts: byName(texts),
  pictures: optional(byName(picture)),
});

const studyFile = record({
  format: text,
  formatVersion: wholeNumber,
  name: optional(text),
  showScoreToParticipant: optional(yesOrNo),
  pairingOrder: optional(oneOf("random", "referenceFirst", "referenceLast", "byParticipant")),
  definition,
});

const template = record({
  definition,
  resultTexts: byName(listOf(text)),
});

/** A tidy copy of a test definition read from JSON; throws WrongShape. */
export function definitionFrom(value) {
  return definition(value, "");
}

/** A tidy copy of a study file read from JSON; throws WrongShape. */
export function studyFileFrom(value) {
  return studyFile(value, "");
}

/** A tidy copy of a blank test of ../../iat/templates; throws WrongShape. */
export function templateFrom(value) {
  return template(value, "");
}
