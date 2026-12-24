// Reading and checking a test file (open-tests/iat-definition, versions 1
// and 2) or a study file (open-tests/iat-study, version 1).
//
// The rules are those of ../../iat/spec.md, and the cases of
// ../../iat/cases/definition-cases.json say which files are refused and for
// what. This is the JavaScript twin of the iOS app's TestDefinition.swift and
// TestImport.swift: the same checks, in the same order.
//
// A problem is a plain object: a code of the cases' "codes" table and the
// values that say where it is, for example
//     { code: "unevenTrials", block: 3 }
//     { code: "sharedStimulus", language: "en", stimulus: "John", categories: ["male", "female"] }
// The sentence shown for a code is the page's own.

import { base64ByteCount, bytesFromBase64 } from "./base64.js";
import { WrongShape, definitionFrom, studyFileFrom } from "./shape.js";
import { asCompared, isBlank, isID, isLanguageCode, member, sortedKeys } from "./text.js";

export const DEFINITION_FORMAT = "open-tests/iat-definition";
export const STUDY_FORMAT = "open-tests/iat-study";
/** A file without pictures is version 1; a file with pictures is version 2. */
export const DEFINITION_VERSIONS = [1, 2];
export const PICTURE_VERSION = 2;
export const STUDY_VERSION = 1;

/** 10 MB: room for a test with pictures. */
export const MAX_FILE_BYTES = 10_485_760;
/** The largest picture a file may hold, in bytes once decoded. */
export const MAX_PICTURE_BYTES = 1_048_576;
export const MAX_TRIALS_PER_BLOCK = 400;
export const MAX_INTER_TRIAL_INTERVAL_MS = 5000;

export const PNG = "image/png";
export const JPEG = "image/jpeg";

// Reading a file

/**
 * Reads a test file or a study file and checks it completely.
 *
 * @param file  the file: its text, or its bytes as a Uint8Array.
 * @param options.reservedIDs  ids the file may not use, such as those of the
 *        tests that come with an app.
 * @param options.canShow  see `problemsOf`.
 * @returns `{ problems: [], definition, study }` for a file that is accepted:
 *        `definition` is a tidy copy of the test (only the fields the format
 *        names, no nulls) and `study` holds the settings of a study file
 *        (`name`, `showScoreToParticipant`, `pairingOrder`, each only when
 *        the file has it), undefined for a test file.
 *        `{ problems: [...] }` for a file that is refused. A file that cannot
 *        be read at all has one problem and no other: "tooLarge" (with
 *        `bytes`), "unreadable" (with `detail`, a few words in English),
 *        "notATest" or "unsupportedVersion".
 */
export function readTestFile(file, { reservedIDs = [], canShow } = {}) {
  const bytes = byteCount(file);
  if (bytes > MAX_FILE_BYTES) return { problems: [{ code: "tooLarge", bytes }] };

  let top;
  try {
    top = JSON.parse(textOf(file));
  } catch (error) {
    return { problems: [unreadable(`The file is not valid JSON: ${error.message}`)] };
  }
  if (typeof top !== "object" || top === null || Array.isArray(top)) {
    return { problems: [unreadable("The file must contain one JSON object.")] };
  }

  const format = member(top, "format");
  const version = versionNamedBy(member(top, "formatVersion"));
  let definition;
  let study;
  try {
    if (format === DEFINITION_FORMAT) {
      if (!DEFINITION_VERSIONS.includes(version)) return { problems: [unsupportedVersion(format, version)] };
      definition = definitionFrom(top);
    } else if (format === STUDY_FORMAT) {
      if (version !== STUDY_VERSION) return { problems: [unsupportedVersion(format, version)] };
      const { name, showScoreToParticipant, pairingOrder, definition: inside } = studyFileFrom(top);
      definition = inside;
      study = withoutUndefined({ name, showScoreToParticipant, pairingOrder });
    } else {
      return { problems: [typeof format === "string" ? { code: "notATest", format } : { code: "notATest" }] };
    }
  } catch (error) {
    if (error instanceof WrongShape) return { problems: [unreadable(error.message)] };
    throw error;
  }

  const problems = [];
  // Only the test inside a study can fail this: a test file got this far
  // because its own format and version are right.
  if (definition.format !== DEFINITION_FORMAT || !DEFINITION_VERSIONS.includes(definition.formatVersion)) {
    problems.push({ code: "studyDefinitionFormat" });
  }
  problems.push(...problemsOf(definition, { canShow }));
  if (new Set(reservedIDs).has(definition.id)) problems.push({ code: "reservedID", id: definition.id });

  return problems.length > 0 ? { problems } : { problems, definition, study };
}

function unreadable(detail) {
  return { code: "unreadable", detail };
}

function unsupportedVersion(format, version) {
  return { code: "unsupportedVersion", format, version };
}

function textOf(file) {
  if (typeof file !== "string") return new TextDecoder("utf-8", { fatal: true }).decode(file);
  // A text may still begin with the mark some editors put at the start of a file.
  return file.startsWith("\uFEFF") ? file.slice(1) : file;
}

/** The size of the file in bytes. A text is counted as it is saved, in UTF-8,
 *  where "è" takes two bytes. */
function byteCount(file) {
  return typeof file === "string" ? new TextEncoder().encode(file).length : file.length;
}

/**
 * The version a file names, to decide whether it is one this code reads.
 * The iOS app is lenient at this point and strict afterwards: 2.7 counts as
 * 2 here, and is then refused as unreadable because a version is a whole
 * number; 3.7 counts as 3, an unsupported version. A file without a version
 * names version 0.
 */
function versionNamedBy(version) {
  if (typeof version === "number") return Math.trunc(version);
  if (typeof version === "boolean") return version ? 1 : 0;
  return 0;
}

function withoutUndefined(object) {
  return Object.fromEntries(Object.entries(object).filter(([, value]) => value !== undefined));
}

/**
 * The text of the file for a definition: JSON with its fields in the order
 * of their names, as the iOS app writes it, so that the same definition
 * always gives the same file.
 */
export function fileText(definition) {
  const inOrder = (key, value) => {
    const isObject = typeof value === "object" && value !== null && !Array.isArray(value);
    return isObject ? Object.fromEntries(sortedKeys(value).map((name) => [name, value[name]])) : value;
  };
  return JSON.stringify(definition, inOrder, 2) + "\n";
}

// What a definition is made of

export function targetsOf(definition) {
  return definition.categories.filter((category) => category.role === "target");
}

export function attributesOf(definition) {
  return definition.categories.filter((category) => category.role === "attribute");
}

/** A Single-Target IAT: one target, sorted with two attributes. */
export function isSingleTarget(definition) {
  return targetsOf(definition).length === 1;
}

/** The category with an id, or undefined. */
export function categoryOf(definition, id) {
  return definition.categories.find((category) => category.id === id);
}

/** The languages of a definition: those it has texts for, in the order of their codes. */
export function languagesOf(definition) {
  return sortedKeys(definition.texts);
}

/** Whether the test has any picture, and so a file of version 2. */
export function hasPictures(definition) {
  return Object.keys(definition.pictures ?? {}).length > 0
    || definition.categories.some((category) => (category.pictures ?? []).length > 0);
}

/** Every word of the test, in every language, each in the form words are compared in. */
export function allWordsOf(definition) {
  const words = new Set();
  for (const category of definition.categories) {
    for (const list of Object.values(category.stimuli)) {
      for (const word of list) words.add(asCompared(word));
    }
  }
  return words;
}

/** The type a file's first bytes say it is: PNG, JPEG, or null for anything else. */
export function pictureTypeOf(bytes) {
  const startsWith = (first) => first.every((byte, index) => bytes[index] === byte);
  if (startsWith([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) return PNG;
  if (startsWith([0xff, 0xd8, 0xff])) return JPEG;
  return null;
}

/** How many bytes the file of a stored picture has; 0 when its data is not base64. */
export function pictureByteCount(picture) {
  return Math.max(0, base64ByteCount(picture.data));
}

function isTargetSlot(slot) {
  return slot === "T1" || slot === "T2";
}

function isAttributeSlot(slot) {
  return slot === "A1" || slot === "A2";
}

/** How many categories a block shows. In a single-target test one of the two
 *  target slots is empty, so a block that names both shows one category less. */
export function categoriesShown(definition, block) {
  const slots = [...block.left, ...block.right];
  const namesBothTargets = slots.includes("T1") && slots.includes("T2");
  return slots.length - (isSingleTarget(definition) && namesBothTargets ? 1 : 0);
}

// Checking a definition

/**
 * Everything that keeps a definition from being used; empty when it is
 * valid. The definition is an object of the right shape, such as the one
 * `readTestFile` gives or the one an editor is working on. Its format and
 * version are checked by `readTestFile`.
 *
 * @param options.canShow  optional: a function that is given the bytes of a
 *        picture (a Uint8Array) and says whether the device can draw it. It
 *        is asked for every picture whose bytes pass the rules of the
 *        format, and a picture it refuses is "unreadablePicture". Without it
 *        the question is not asked.
 */
export function problemsOf(definition, { canShow } = {}) {
  return [
    ...identityProblems(definition),
    ...categoryProblems(definition),
    ...textProblems(definition),
    ...pictureProblems(definition, canShow),
    ...referenceProblems(definition),
    ...blockProblems(definition),
    ...scoringRuleProblems(definition),
    ...scoringPairProblems(definition),
  ];
}

function identityProblems(definition) {
  const problems = [];
  if (!isID(definition.id)) problems.push({ code: "invalidID" });
  if (isBlank(definition.version)) problems.push({ code: "missingVersion" });
  return problems;
}

function categoryProblems(definition) {
  const problems = [];
  const targets = targetsOf(definition).length;
  if (targets < 1 || targets > 2 || attributesOf(definition).length !== 2) {
    problems.push({ code: "wrongCategories" });
  }
  const ids = definition.categories.map((category) => category.id);
  if (new Set(ids).size !== ids.length) problems.push({ code: "repeatedCategory" });
  for (const id of ids) {
    if (!isID(id)) problems.push({ code: "invalidCategoryID", category: id });
  }
  return problems;
}

function textProblems(definition) {
  const problems = [];
  const language = definition.defaultLanguage;
  if (Object.keys(definition.texts).length === 0) problems.push({ code: "noTexts" });
  if (member(definition.texts, language) === undefined) {
    problems.push({ code: "defaultLanguageWithoutTexts", language });
  }
  if (isBlank(member(definition.name, language) ?? "")) problems.push({ code: "missingName", language });
  // Only the languages that have texts are looked at: a language with
  // labels and words but no texts is not offered to anyone.
  for (const offered of languagesOf(definition)) {
    problems.push(...languageProblems(definition, offered));
  }
  return problems;
}

function languageProblems(definition, language) {
  const problems = [];
  if (!isLanguageCode(language)) problems.push({ code: "invalidLanguage", language });

  for (const category of definition.categories) {
    const place = { category: category.id, language };
    if (isBlank(member(category.label, language) ?? "")) problems.push({ code: "missingLabel", ...place });
    const words = member(category.stimuli, language) ?? [];
    if (words.length === 0 && (category.pictures ?? []).length === 0) problems.push({ code: "noStimuli", ...place });
    if (words.some(isBlank)) problems.push({ code: "emptyStimulus", ...place });
  }
  problems.push(...repeatedWordProblems(definition, language));

  const texts = definition.texts[language];
  if (texts.instructions.length !== definition.blocks.length) {
    problems.push({ code: "wrongInstructionCount", language });
  }
  if (texts.interpretation.length !== 2 * definition.scoring.thresholds.length + 1) {
    problems.push({ code: "wrongInterpretationCount", language });
  }
  if (isBlank(texts.title) || isBlank(texts.start) || isBlank(texts.continue)) {
    problems.push({ code: "missingTitleOrButtons", language });
  }
  return problems;
}

/** A word twice in one category, or in two categories, in one language. */
function repeatedWordProblems(definition, language) {
  const problems = [];
  const seenIn = new Map(); // word -> id of the last category that lists it
  for (const category of definition.categories) {
    for (const word of member(category.stimuli, language) ?? []) {
      const earlier = seenIn.get(asCompared(word));
      if (earlier === category.id) {
        problems.push({ code: "repeatedStimulus", category: category.id, language, stimulus: word });
      } else if (earlier !== undefined) {
        problems.push({ code: "sharedStimulus", categories: [earlier, category.id], language, stimulus: word });
      }
      seenIn.set(asCompared(word), category.id);
    }
  }
  return problems;
}

/** What is wrong with the pictures of the definition and with the lists that name them. */
function pictureProblems(definition, canShow) {
  const problems = [];
  const stored = definition.pictures ?? {};
  const namedSomewhere = definition.pictures != null
    || definition.categories.some((category) => category.pictures != null);
  // Also when the list or the set is empty: version 1 has no such field at all.
  if (definition.formatVersion < PICTURE_VERSION && namedSomewhere) {
    problems.push({ code: "picturesNeedVersion2" });
  }

  const owner = new Map(); // picture -> id of the first category that lists it
  for (const category of definition.categories) {
    const seenHere = new Set();
    for (const picture of category.pictures ?? []) {
      if (member(stored, picture) === undefined) {
        problems.push({ code: "unknownPicture", category: category.id, picture });
      }
      if (seenHere.has(picture)) {
        problems.push({ code: "repeatedPicture", category: category.id, picture });
      } else if (owner.has(picture)) {
        problems.push({ code: "sharedPicture", categories: [owner.get(picture), category.id], picture });
      } else {
        owner.set(picture, category.id);
      }
      seenHere.add(picture);
    }
  }

  const words = allWordsOf(definition);
  for (const name of sortedKeys(stored)) {
    const picture = stored[name];
    if (!isID(name)) problems.push({ code: "invalidPictureName", picture: name });
    problems.push(...fileProblems(name, picture, canShow));
    for (const language of sortedKeys(picture.description)) {
      if (!isLanguageCode(language)) problems.push({ code: "invalidLanguage", language, picture: name });
    }
    if (!owner.has(name)) problems.push({ code: "unusedPicture", picture: name });
    // The name is what a saved session gives as the stimulus of a picture
    // trial, so it may not also be a word.
    if (words.has(asCompared(name))) problems.push({ code: "pictureNamedAsWord", picture: name });
  }
  return problems;
}

/** What is wrong with the file of one picture: at most one problem. */
function fileProblems(name, picture, canShow) {
  const bytes = bytesFromBase64(picture.data);
  const isOfItsType = bytes !== null && bytes.length > 0
    && [PNG, JPEG].includes(picture.type) && pictureTypeOf(bytes) === picture.type;
  if (!isOfItsType) return [{ code: "invalidPicture", picture: name }];
  if (bytes.length > MAX_PICTURE_BYTES) return [{ code: "pictureTooLarge", picture: name }];
  if (canShow && !canShow(bytes)) return [{ code: "unreadablePicture", picture: name }];
  return [];
}

function referenceProblems(definition) {
  const { target, attribute } = definition.reference;
  const namesBoth = categoryOf(definition, target)?.role === "target"
    && categoryOf(definition, attribute)?.role === "attribute";
  return namesBoth ? [] : [{ code: "invalidReference" }];
}

function blockProblems(definition) {
  const problems = [];
  if (definition.blocks.length === 0) problems.push({ code: "noBlocks" });
  definition.blocks.forEach((block, index) => {
    const code = blockProblem(definition, block);
    if (code !== null) problems.push({ code, block: index + 1 });
  });
  return problems;
}

/** The code of what is wrong with a block, or null. Only the first thing
 *  found is reported for a block: the later checks build on the earlier ones. */
function blockProblem(definition, block) {
  const slots = [...block.left, ...block.right];
  if (block.left.length === 0 || block.right.length === 0 || new Set(slots).size !== slots.length) {
    return "invalidSides";
  }

  let shown = slots.length;
  if (isSingleTarget(definition)) {
    // One of the two target slots is empty and the session decides
    // which, so a block that shows the target must offer both sides.
    const targetOnBothSides = block.left.some(isTargetSlot) && block.right.some(isTargetSlot);
    const namesTarget = slots.some(isTargetSlot);
    if (namesTarget && !(slots.includes("T1") && slots.includes("T2") && targetOnBothSides)) {
      return "singleTargetSlots";
    }
    if (!block.left.some(isAttributeSlot) || !block.right.some(isAttributeSlot)) {
      return "singleTargetNeedsAttributes";
    }
    shown = categoriesShown(definition, block);
  }

  const { trials, proportions } = block;
  if (proportions != null) {
    // Proportions are for blocks that show a single target with both attributes.
    if (!isSingleTarget(definition) || shown !== 3) return "proportionsNotAllowed";
    const { target, pairedAttribute, otherAttribute } = proportions;
    if (target <= 0 || pairedAttribute <= 0 || otherAttribute <= 0) return "invalidProportions";
    const miniBlock = target + pairedAttribute + otherAttribute;
    if (trials <= 0 || trials % miniBlock !== 0) return "unevenMiniBlocks";
  } else if (trials <= 0 || trials % shown !== 0) {
    return "unevenTrials";
  }
  return trials > MAX_TRIALS_PER_BLOCK ? "tooManyTrials" : null;
}

function scoringRuleProblems(definition) {
  const problems = [];
  const { method, thresholds, fastBelowMs, dropAboveMs, dropBelowMs, maxFastProportion } = definition.scoring;
  if (method !== "greenwald2003") problems.push({ code: "unknownScoringMethod" });

  const ascending = thresholds.every((value, index) => index === 0 || thresholds[index - 1] < value);
  if (thresholds.length === 0 || thresholds.some((value) => value <= 0) || !ascending) {
    problems.push({ code: "invalidThresholds" });
  }
  if (!(fastBelowMs >= 0 && dropAboveMs > fastBelowMs)) problems.push({ code: "invalidLatencyLimits" });
  if (dropBelowMs != null && !(dropBelowMs >= 0 && dropBelowMs < dropAboveMs)) {
    problems.push({ code: "invalidDropBelow" });
  }
  if (!(maxFastProportion >= 0 && maxFastProportion <= 1)) problems.push({ code: "invalidFastProportion" });

  const pause = definition.interTrialIntervalMs;
  if (!(pause >= 0 && pause <= MAX_INTER_TRIAL_INTERVAL_MS)) problems.push({ code: "invalidInterTrialInterval" });
  return problems;
}

/**
 * Whether a combined block puts the first target on the side of the first
 * attribute; null for a block that does not show one target and one
 * attribute on each side.
 */
function pairsFirstSlots(block) {
  const isCombined = [block.left, block.right].every(
    (side) => side.length === 2 && side.some(isTargetSlot) && side.some(isAttributeSlot),
  );
  return isCombined ? block.left.includes("T1") === block.left.includes("A1") : null;
}

function scoringPairProblems(definition) {
  const problems = [];
  const { blocks } = definition;
  const { pairs } = definition.scoring;
  if (pairs.length === 0) problems.push({ code: "noScoringPairs" });

  const firstPairings = [];
  const scored = [];
  for (const pair of pairs) {
    if (pair.length !== 2 || !pair.every((number) => number >= 1 && number <= blocks.length)) {
      problems.push({ code: "invalidScoringPair" });
      continue;
    }
    scored.push(...pair);
    const first = pairsFirstSlots(blocks[pair[0] - 1]);
    const second = pairsFirstSlots(blocks[pair[1] - 1]);
    if (first === null || second === null) {
      problems.push({ code: "scoredBlockNotCombined" });
      continue;
    }
    // The second block of a pair must reverse the pairing of the first.
    if (first === second) problems.push({ code: "pairingNotReversed", pair: [...pair] });
    firstPairings.push(first);
  }
  if (new Set(firstPairings).size > 1) problems.push({ code: "mixedFirstPairings" });
  if (new Set(scored).size !== scored.length) problems.push({ code: "blockScoredTwice" });
  return problems;
}
