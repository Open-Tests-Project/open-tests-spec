// The page's sentences: what it says for each thing still to put right in a
// test being written (an "issue" of core/draft.js) and for each thing wrong
// with a file (a "problem" of core/definition.js).
//
// The cores give codes and places; what a person reads is written here, in
// one place, so that the page can be translated by translating this file.

/** A language's name in English, with its code: "Italian (it)". */
export function languageName(code) {
  let name;
  try {
    name = new Intl.DisplayNames(["en"], { type: "language", fallback: "none" }).of(code);
  } catch {
    name = undefined; // not a code the browser can read
  }
  return name ? `${name} (${code})` : `“${code}”`;
}

/** What the page calls a category by its role and its place among those of its role. */
export function roleName(definition, category) {
  const ofRole = definition.categories.filter((other) => other.role === category.role);
  const noun = category.role === "target" ? "target" : "attribute";
  if (ofRole.length === 1) return `The ${noun}`;
  return `${ofRole.indexOf(category) === 0 ? "First" : "Second"} ${noun}`;
}

/** A category as a sentence names it: its label, or its role while it has none. */
export function categoryName(definition, place, language) {
  const category = definition.categories[place - 1];
  if (!category) return `category ${place}`;
  const label = (category.label[language] ?? "").trim();
  return label ? `“${label}”` : roleName(definition, category).toLowerCase();
}

/**
 * The sentence for an issue of a draft, and the field that puts it right
 * (the `data-field` of an element of the form).
 */
export function issueSentence(issue, definition, shownLanguage) {
  const inLanguage = issue.language && issue.language !== shownLanguage
    ? ` in ${languageName(issue.language)}` : "";
  const named = (place) => categoryName(definition, place, issue.language);
  switch (issue.code) {
    case "invalidLanguage":
      return { text: `${languageName(issue.language)} is not a language code: two or three lowercase letters, such as en or it.`, field: "languages" };
    case "noName":
      return { text: `The test has no name${inLanguage}.`, field: "name", language: issue.language };
    case "invalidID":
      return { text: "The id must be 1 to 64 lowercase letters, digits or hyphens, starting with a letter or a digit.", field: "id" };
    case "idTaken":
      return { text: "A test that comes with the apps has this id. Give this test another one.", field: "id" };
    case "noVersion":
      return { text: "The test has no version.", field: "version" };
    case "noLabel":
      return { text: `${capital(named(issue.category))} has no label${inLanguage}.`, field: `label-${issue.category}`, language: issue.language };
    case "noWords":
      return { text: `${capital(named(issue.category))} has no words and no pictures${inLanguage}, or an empty word.`, field: `words-${issue.category}`, language: issue.language };
    case "repeatedWord":
      return { text: `“${issue.word}” is twice in ${named(issue.category)}${inLanguage}.`, field: `words-${issue.category}`, language: issue.language };
    case "sharedWord":
      return { text: `“${issue.word}” is in both ${named(issue.categories[0])} and ${named(issue.categories[1])}${inLanguage}. A word belongs to one category.`, field: `words-${issue.categories[1]}`, language: issue.language };
    case "noButtonText":
      return { text: `The start button or the continue button has no text${inLanguage}.`, field: "text-start", language: issue.language };
    case "pictureNamedAsWord":
      return { text: `The picture “${issue.picture}” has the name of a word of the test. Give the picture another name.`, field: `picture-${issue.picture}` };
    default:
      return { text: issue.code, field: null };
  }
}

function capital(text) {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** The sentence for a problem of a test file or a study file. */
export function problemSentence(problem) {
  const { category, language, picture, block, stimulus } = problem;
  const both = (problem.categories ?? []).join(" and ");
  const sentences = {
    unreadable: () => `The file cannot be read as a test: it is not JSON, or a field is missing or holds the wrong kind of value.${problem.detail ? ` (${problem.detail})` : ""}`,
    tooLarge: () => "The file is larger than 10 MB, the most a test file may be.",
    notATest: () => `This is not a test file or a study file${problem.format ? `: its format is “${problem.format}”` : ": it names no format"}.`,
    unsupportedVersion: () => `The file is of version ${problem.version} of its format, which this page does not know.`,
    studyDefinitionFormat: () => "The test inside the study file is not a test file of version 1 or 2.",
    reservedID: () => `The id “${problem.id}” belongs to a test that comes with the apps. An app will not take a file with this id.`,
    invalidID: () => "The id must be 1 to 64 lowercase letters, digits or hyphens, starting with a letter or a digit.",
    missingVersion: () => "The version is empty.",
    wrongCategories: () => "A test needs one or two targets and exactly two attributes.",
    repeatedCategory: () => "Two categories have the same id.",
    invalidCategoryID: () => `The category id “${category}” must be 1 to 64 lowercase letters, digits or hyphens.`,
    noTexts: () => "The file has no texts in any language.",
    defaultLanguageWithoutTexts: () => `The default language, ${languageName(language)}, has no texts.`,
    missingName: () => `The test has no name in its default language, ${languageName(language)}.`,
    invalidLanguage: () => (picture
      ? `The picture “${picture}” has a description in “${language}”, which is not a language code.`
      : `“${language}” is not a language code: two or three lowercase letters, such as en or it.`),
    missingLabel: () => `The category ${category} has no label in ${languageName(language)}.`,
    noStimuli: () => `The category ${category} has no words in ${languageName(language)}, and no pictures.`,
    emptyStimulus: () => `The category ${category} has an empty word in ${languageName(language)}.`,
    repeatedStimulus: () => `The category ${category} lists “${stimulus}” twice in ${languageName(language)}.`,
    sharedStimulus: () => `“${stimulus}” is in two categories in ${languageName(language)}: ${both}.`,
    picturesNeedVersion2: () => "A file with pictures must be of version 2 of the format.",
    invalidPictureName: () => `The picture name “${picture}” must be 1 to 64 lowercase letters, digits or hyphens, starting with a letter or a digit.`,
    invalidPicture: () => `The picture “${picture}” is not a PNG or a JPEG file in base64 with the type that says which.`,
    pictureTooLarge: () => `The picture “${picture}” is larger than 1 MB.`,
    unreadablePicture: () => `This browser cannot draw the picture “${picture}”.`,
    unknownPicture: () => `The category ${category} lists the picture “${picture}”, which the file does not hold.`,
    unusedPicture: () => `No category lists the picture “${picture}”.`,
    repeatedPicture: () => `The category ${category} lists the picture “${picture}” twice.`,
    sharedPicture: () => `The picture “${picture}” is in two categories: ${both}.`,
    pictureNamedAsWord: () => `The picture name “${picture}” is also a word of the test.`,
    wrongInstructionCount: () => `${languageName(language)} does not have one instruction text for each block.`,
    wrongInterpretationCount: () => `${languageName(language)} does not have one result text for each band of the score.`,
    missingTitleOrButtons: () => `${languageName(language)} lacks the title, or the text of the start or of the continue button.`,
    invalidReference: () => "What a positive score stands for must name a target and an attribute of the test.",
    noBlocks: () => "The test has no blocks.",
    invalidSides: () => `Block ${block} has an empty side, or the same category twice.`,
    singleTargetSlots: () => `Block ${block}: with a single target, a block that shows it needs T1 on one side and T2 on the other.`,
    singleTargetNeedsAttributes: () => `Block ${block}: with a single target, each side needs an attribute.`,
    proportionsNotAllowed: () => `Block ${block} has proportions, which are for blocks that show a single target with both attributes.`,
    invalidProportions: () => `Block ${block}: a proportion is zero or less.`,
    unevenMiniBlocks: () => `Block ${block}: its trials do not fill whole mini-blocks.`,
    unevenTrials: () => `Block ${block}: its trials cannot be split evenly over the categories it shows.`,
    tooManyTrials: () => `Block ${block} has more than 400 trials.`,
    unknownScoringMethod: () => "The scoring method is not one this format has.",
    invalidThresholds: () => "The thresholds of the score are empty, or not positive and ascending.",
    invalidLatencyLimits: () => "Scoring: dropAboveMs must be larger than fastBelowMs, and neither may be negative.",
    invalidDropBelow: () => "Scoring: dropBelowMs must be between 0 and dropAboveMs.",
    invalidFastProportion: () => "Scoring: maxFastProportion must be between 0 and 1.",
    invalidInterTrialInterval: () => "The pause between trials must be between 0 and 5000 ms.",
    noScoringPairs: () => "Scoring needs at least one pair of blocks.",
    invalidScoringPair: () => "A scoring pair does not name two blocks the test has.",
    scoredBlockNotCombined: () => "A scored block does not show a target and an attribute on each side.",
    pairingNotReversed: () => `Scoring pair ${(problem.pair ?? []).join(" and ")}: the second block must reverse the pairing of the first.`,
    mixedFirstPairings: () => "The first blocks of the scoring pairs do not all show the same pairing.",
    blockScoredTwice: () => "A block is in two scoring pairs.",
  };
  return (sentences[problem.code] ?? (() => problem.code))();
}

/** Why a picture was not added, for a refusal of core/draft.js or of the picture maker. */
export function pictureRefusalSentence(why, fileName) {
  const file = fileName ? `“${fileName}”` : "The file";
  switch (why) {
    case "unreadable": return `${file} is not a picture this browser can read.`;
    case "notAPicture": return `${file} is not a PNG or a JPEG file.`;
    case "pictureTooLarge": return `${file} is larger than 1 MB even when made smaller.`;
    case "tooManyPictures": return `${file} was not added: the pictures of a test may weigh 6 MB together, about forty photos.`;
    default: return `${file} was not added.`;
  }
}

/** The short texts of a language that have a field of their own, with what each is for. */
export const shortTexts = [
  ["start", "Start button"],
  ["continue", "Continue button"],
  ["left", "Left answer"],
  ["right", "Right answer"],
  ["or", "Between two labels"],
  ["testType", "Kind of test, under the title"],
  ["enterParticipantName", "Asking for the participant's name"],
  ["participantName", "Before the participant's name"],
  ["unknownParticipant", "A participant without a name"],
  ["yourScore", "Before the score"],
  ["whichSuggests", "Between the score and its result text"],
  ["notValid", "When the session is not valid"],
  ["moreInfo", "More information, on the result screen"],
];

/**
 * The range of D a band of the result texts stands for; bands are counted
 * from 0, the strongest positive one first. A D exactly on a threshold
 * belongs to the stronger band on the positive side and to the weaker one on
 * the negative side, so every range here starts at its lower edge.
 */
export function bandRange(thresholds, band) {
  const count = thresholds.length;
  const show = (number) => number.toFixed(2).replace("-", "\u2212");
  // The edges of the bands from the top down: 0.65, 0.35, 0.15, -0.15, -0.35, -0.65.
  const edges = [...thresholds].reverse().concat(thresholds.map((threshold) => -threshold));
  if (band === 0) return `D of ${show(edges[0])} or more`;
  if (band === 2 * count) return `D under ${show(edges[edges.length - 1])}`;
  return `D from ${show(edges[band])} to under ${show(edges[band - 1])}`;
}
