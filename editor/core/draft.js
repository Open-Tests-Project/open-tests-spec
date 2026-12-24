// A test being written or changed by hand, for an editor.
//
// The draft owns a test definition and changes it through steps that keep it
// coherent: the test's id follows its name until someone types an id, a
// category's id follows its label, and the result texts are rewritten from
// the category labels until someone edits them. The block structure and the
// scoring rules are not edited here: they come from a blank test or from the
// test the draft was started from.
//
// The rules are those of "Writing a test in an editor" in ../../iat/spec.md,
// and ../../iat/cases/draft-cases.json says what every step must give. This
// is the JavaScript twin of the iOS app's TestDraft.swift.
//
// Categories and blocks are given by their place in the file, counted from
// 1, as the cases and the problems of a file give them. A band of the result
// texts is counted from 0, as in the description of the scoring.

import { base64FromBytes } from "./base64.js";
import {
  MAX_PICTURE_BYTES, PICTURE_VERSION, allWordsOf, attributesOf, categoryOf, fileText, hasPictures,
  isSingleTarget, languagesOf, pictureByteCount, pictureTypeOf, problemsOf, targetsOf,
} from "./definition.js";
import { definitionFrom, templateFrom } from "./shape.js";
import {
  asCompared, isBlank, isID, isLanguageCode, member, slug, sortedKeys, trimmed, withoutSpacesAround,
} from "./text.js";

export { slug, wordsIn } from "./text.js";

/** The kinds of blank test: two targets in seven blocks, or one target (Single-Target IAT). */
export const KINDS = ["standard", "single-target"];

/**
 * The most the files of a test's pictures may weigh together, in bytes, for
 * an editor to add one more: 6 MB. In base64 that is 8 MB of the 10 MB a
 * test file may be, which leaves room for everything else.
 */
export const MAX_PICTURES_BYTES = 6 * 1_048_576;

/** The id of a test whose name gives none. */
export const NEW_TEST_ID = "new-test";

/** The texts of a language that `setText` may set, named as in the test file. */
export const TEXT_FIELDS = [
  "title", "testType", "enterParticipantName", "participantName", "unknownParticipant", "start", "continue",
  "left", "right", "or", "yourScore", "whichSuggests", "notValid", "moreInfo",
];

/** The name a picture gets from a text, such as the name of its file: made
 *  like an id, and "picture" when the text gives none. */
export function pictureName(text) {
  return slug(text) || "picture";
}

export class TestDraft {
  #definition;
  #takenIDs;
  #canChangeID;
  #idFollowsName;
  /** Languages whose result texts are rewritten whenever a label changes. */
  #writtenResultTexts = new Set();
  /** The blank tests, by kind: their definition and the patterns of their result texts. */
  #templates;
  /** The kind of a draft that started blank, used again when a language is added. */
  #startedFrom;

  // Starting a draft
  //
  // `templates` is always needed: { standard: …, "single-target": … }, each
  // the content of the file of that name in ../../iat/templates. The page
  // fetches them; nothing is read from a disk here.

  /** Use one of the three starts below. */
  constructor(definition, { templates, takenIDs, canChangeID, startedFrom }) {
    this.#definition = definition;
    this.#templates = Object.fromEntries(KINDS.map((kind) => [kind, templateFrom(member(templates, kind))]));
    this.#takenIDs = new Set(takenIDs);
    this.#canChangeID = canChangeID;
    this.#idFollowsName = canChangeID;
    this.#startedFrom = startedFrom;
  }

  /**
   * A blank test of a kind, in one language. Languages the blank tests do
   * not have start from the English texts.
   * @param options.takenIDs  ids the test may not take: those of the tests
   *        that come with an app and of the other tests on the device.
   */
  static blank(kind, language, { templates, takenIDs = [] }) {
    if (!KINDS.includes(kind)) throw new RangeError(`There is no blank test of the kind “${kind}”.`);
    const definition = templateFrom(member(templates, kind)).definition;
    const source = member(definition.texts, language) === undefined ? "en" : language;
    definition.name = { [language]: member(definition.name, source) ?? "" };
    definition.texts = { [language]: definition.texts[source] };
    for (const category of definition.categories) {
      category.label = { [language]: "" };
      category.stimuli = { [language]: [] };
    }
    definition.defaultLanguage = language;

    const draft = new TestDraft(definition, { templates, takenIDs, canChangeID: true, startedFrom: kind });
    definition.id = draft.#freeID(NEW_TEST_ID);
    draft.writeResultTexts(language);
    return draft;
  }

  /**
   * A copy of a test, to change into a new one.
   * @param source  a definition, such as the one `readTestFile` gives. It is not changed.
   * @param options.suffix  added to the name in every language: the page's word for a copy.
   */
  static copyOf(source, { templates, suffix = "(copy)", takenIDs = [] }) {
    const definition = definitionFrom(source);
    // One more source names the test the copy was made from, as it was. The
    // sentence is the one the shared cases give, in English in every app.
    const sourceName = member(definition.name, definition.defaultLanguage) ?? definition.id;
    definition.sources.push(`Based on “${sourceName}” (${definition.id}, version ${definition.version}).`);
    for (const language of Object.keys(definition.name)) {
      definition.name[language] = `${definition.name[language]} ${suffix}`;
    }
    definition.version = "1.0.0";
    delete definition.reference.note;

    const draft = new TestDraft(definition, { templates, takenIDs, canChangeID: true, startedFrom: null });
    definition.id = draft.#freeID(slug(member(definition.name, definition.defaultLanguage) ?? ""));
    return draft;
  }

  /**
   * A test that exists, to change in place. Its id stays, and no id is
   * taken for it: set `takenIDs` afterwards if you wish, it makes no issue.
   * @param definition  a definition, such as the one `readTestFile` gives. It is not changed.
   */
  static editing(definition, { templates }) {
    const copy = definitionFrom(definition);
    return new TestDraft(copy, { templates, takenIDs: [], canChangeID: false, startedFrom: null });
  }

  // What the draft is

  /** The definition as it is now. Read it; change it only through the steps. */
  get definition() { return this.#definition; }
  get id() { return this.#definition.id; }
  /** False when the draft changes a test that exists: its id is what identifies it. */
  get canChangeID() { return this.#canChangeID; }
  /** Whether the id is rewritten from the name in the default language. */
  get idFollowsName() { return this.#idFollowsName; }
  /** The languages whose result texts are being written from the labels. */
  get writtenResultTexts() { return new Set(this.#writtenResultTexts); }

  /** The ids other tests have, as a Set. */
  get takenIDs() { return this.#takenIDs; }
  /** The ids other tests have, as they are from now on: any list or set. */
  set takenIDs(ids) { this.#takenIDs = new Set(ids); }

  #hasLanguage(language) {
    return member(this.#definition.texts, language) !== undefined;
  }

  /** The category at a place counted from 1, or undefined. */
  #category(place) {
    return Number.isInteger(place) ? this.#definition.categories[place - 1] : undefined;
  }

  // Name, id, version

  /** Sets the name and the title participants see, which an editor shows as one. */
  setName(name, language) {
    const definition = this.#definition;
    if (!this.#hasLanguage(language)) return;
    definition.name[language] = name;
    definition.texts[language].title = name;
    if (this.#idFollowsName && language === definition.defaultLanguage) {
      definition.id = this.#freeID(slug(name));
    }
  }

  /** Sets the id as typed. From then on it no longer follows the name. */
  setID(id) {
    if (!this.#canChangeID) return;
    this.#idFollowsName = false;
    this.#definition.id = id;
  }

  setVersion(version) { this.#definition.version = version; }
  setLicense(license) { this.#definition.license = license; }
  setSources(sources) { this.#definition.sources = [...sources]; }

  // Categories

  /** Sets a category's label. In the default language the category's id
   *  follows, because the id is what the data files show. */
  setLabel(label, place, language) {
    const category = this.#category(place);
    if (category === undefined || !this.#hasLanguage(language)) return;
    category.label[language] = label;
    if (language === this.#definition.defaultLanguage) this.#renameCategory(category, label);
    if (this.#writtenResultTexts.has(language)) this.writeResultTexts(language);
  }

  /** Sets the words of a category in a language: a list of texts, such as `wordsIn` gives. */
  setWords(words, place, language) {
    const category = this.#category(place);
    if (category === undefined || !this.#hasLanguage(language)) return;
    category.stimuli[language] = [...words];
  }

  /** Which pairing a positive score stands for: the ids of a target and of an attribute. */
  setReference(target, attribute) {
    const definition = this.#definition;
    if (categoryOf(definition, target)?.role !== "target") return;
    if (categoryOf(definition, attribute)?.role !== "attribute") return;
    definition.reference.target = target;
    definition.reference.attribute = attribute;
    for (const language of this.#writtenResultTexts) this.writeResultTexts(language);
  }

  /** Gives a category the id made from its label, and the reference follows. */
  #renameCategory(category, label) {
    const { categories, reference } = this.#definition;
    let base = slug(label);
    if (base === "") {
      // A label that gives no letters or digits: "target-1", "attribute-2",
      // by the category's role and its place among those of its role.
      const upToIt = categories.slice(0, categories.indexOf(category) + 1);
      base = `${category.role}-${upToIt.filter((other) => other.role === category.role).length}`;
    }
    const taken = (id) => categories.some((other) => other !== category && other.id === id);
    const id = firstFree(base, taken);
    if (id === category.id) return;
    if (reference.target === category.id) reference.target = id;
    if (reference.attribute === category.id) reference.attribute = id;
    category.id = id;
  }

  // Pictures

  /**
   * Why a file (a Uint8Array) cannot be added as a picture: "notAPicture",
   * "pictureTooLarge" or "tooManyPictures", asked in that order; null when
   * it can. Making a picked photo fit is the page's work, before this.
   */
  pictureRefusal(file) {
    if (file.length === 0 || pictureTypeOf(file) === null) return "notAPicture";
    if (file.length > MAX_PICTURE_BYTES) return "pictureTooLarge";
    const stored = Object.values(this.#definition.pictures ?? {});
    const storedBytes = stored.reduce((sum, picture) => sum + pictureByteCount(picture), 0);
    return storedBytes + file.length > MAX_PICTURES_BYTES ? "tooManyPictures" : null;
  }

  /**
   * Adds a picture at the end of a category's pictures, under a name made
   * from `wanted`: "apple", or "apple-2", "apple-3"… when a picture or a
   * word of the test is called that already.
   * @param file  the bytes of a PNG or JPEG file, as a Uint8Array.
   * @returns the name, or null when the file is refused or the category is not there.
   */
  addPicture(file, wanted, place) {
    const definition = this.#definition;
    const category = this.#category(place);
    if (category === undefined || this.pictureRefusal(file) !== null) return null;
    const words = allWordsOf(definition);
    const taken = (name) => member(definition.pictures, name) !== undefined || words.has(name);
    const name = firstFree(pictureName(wanted), taken);
    const picture = { type: pictureTypeOf(file), data: base64FromBytes(file) };
    definition.pictures = { ...definition.pictures, [name]: picture };
    category.pictures = [...(category.pictures ?? []), name];
    return name;
  }

  /** Takes a picture out of the test and out of every list that names it.
   *  False when no picture and no list has the name. */
  removePicture(name) {
    const { categories, pictures } = this.#definition;
    const isStored = member(pictures, name) !== undefined;
    const isListed = categories.some((category) => (category.pictures ?? []).includes(name));
    if (!isStored && !isListed) return false;
    if (isStored) delete pictures[name];
    for (const category of categories) {
      if (category.pictures) category.pictures = category.pictures.filter((listed) => listed !== name);
    }
    return true;
  }

  /**
   * Gives a picture the name made from a text, which is what the data files
   * show for it. It keeps its place in the list and its description.
   * @returns the name the picture has now; null, and nothing changes, when
   *        there is no such picture, the text gives no name, or another
   *        picture or a word of the test is called that.
   */
  renamePicture(name, text) {
    const { categories, pictures } = this.#definition;
    const picture = member(pictures, name);
    if (picture === undefined) return null;
    const renamed = slug(text);
    if (renamed === name) return name;
    const isTaken = member(pictures, renamed) !== undefined || allWordsOf(this.#definition).has(renamed);
    if (renamed === "" || isTaken) return null;
    delete pictures[name];
    pictures[renamed] = picture;
    for (const category of categories) {
      if (!category.pictures) continue;
      category.pictures = category.pictures.map((listed) => (listed === name ? renamed : listed));
    }
    return renamed;
  }

  /** Says what a picture shows, in a language of the test, for screen
   *  readers and lists. A blank description is left out of the file. */
  setPictureDescription(text, name, language) {
    const picture = member(this.#definition.pictures, name);
    if (picture === undefined || !this.#hasLanguage(language)) return;
    const description = { ...picture.description };
    if (isBlank(text)) delete description[language];
    else description[language] = text;
    if (Object.keys(description).length === 0) delete picture.description;
    else picture.description = description;
  }

  // Texts

  /** Sets one of the texts of a language, named by `field` as in the test file ("start", "continue"…). */
  setText(text, field, language) {
    if (!TEXT_FIELDS.includes(field) || !this.#hasLanguage(language)) return;
    this.#definition.texts[language][field] = text;
  }

  /** The optional description of the test. An empty one is left out of the file. */
  setAbout(about, language) {
    if (!this.#hasLanguage(language)) return;
    const texts = this.#definition.texts[language];
    if (isBlank(about)) delete texts.about;
    else texts.about = about;
  }

  /** Sets the instructions shown before a block, counted from 1. */
  setInstructions(text, block, language) {
    const instructions = member(this.#definition.texts, language)?.instructions ?? [];
    if (!isPlaceIn(instructions, block - 1)) return;
    instructions[block - 1] = text;
  }

  /** Sets one of the result texts by hand; the band is counted from 0. The
   *  texts of that language are then no longer rewritten when a label changes. */
  setResultText(text, band, language) {
    const interpretation = member(this.#definition.texts, language)?.interpretation ?? [];
    if (!isPlaceIn(interpretation, band)) return;
    interpretation[band] = text;
    this.#writtenResultTexts.delete(language);
  }

  /** Whether the result texts of a language can be written from the
   *  category labels: the blank tests have patterns for English and Italian. */
  canWriteResultTexts(language) {
    return this.#patterns(language) !== null && this.#hasLanguage(language);
  }

  /** Writes the result texts of a language from the category labels, and
   *  keeps them in step with the labels until one is edited by hand.
   *  False when there are no patterns for the language. */
  writeResultTexts(language) {
    if (!this.canWriteResultTexts(language)) return false;
    const definition = this.#definition;
    const { reference } = definition;
    const label = (category) => withoutSpacesAround(member(category?.label, language) ?? "");
    const labels = {
      target: label(categoryOf(definition, reference.target)),
      otherTarget: label(targetsOf(definition).find((category) => category.id !== reference.target)),
      attribute: label(categoryOf(definition, reference.attribute)),
      otherAttribute: label(attributesOf(definition).find((category) => category.id !== reference.attribute)),
    };
    // A pattern has {target}, {otherTarget}, {attribute} and
    // {otherAttribute} where the labels go.
    definition.texts[language].interpretation = this.#patterns(language).map((pattern) =>
      pattern.replace(/\{(\w+)\}/g, (whole, name) => member(labels, name) ?? whole));
    this.#writtenResultTexts.add(language);
    return true;
  }

  /** The patterns of the result texts in a language, for a test of this
   *  kind and with this many bands; null when there are none. */
  #patterns(language) {
    const kind = isSingleTarget(this.#definition) ? "single-target" : "standard";
    const patterns = member(this.#templates[kind].resultTexts, language);
    const bands = 2 * this.#definition.scoring.thresholds.length + 1;
    return patterns !== undefined && patterns.length === bands ? patterns : null;
  }

  // Languages

  /**
   * Adds a language. Names, labels and words start as copies of the
   * default language, to be translated. The other texts come from the
   * blank test when the draft started blank and the blank test has the
   * language; otherwise they are copies too.
   * @returns false when it is not a language code or is there already.
   */
  addLanguage(code) {
    const definition = this.#definition;
    const source = definition.defaultLanguage;
    const sourceTexts = member(definition.texts, source);
    if (!isLanguageCode(code) || this.#hasLanguage(code) || sourceTexts === undefined) return false;

    const blank = this.#startedFrom === null ? undefined : this.#templates[this.#startedFrom].definition;
    const translated = member(blank?.texts, code);
    const texts = structuredClone(translated ?? sourceTexts);
    if (translated !== undefined) {
      texts.title = sourceTexts.title;
      copyMember(sourceTexts, "about", texts, "about");
    }
    definition.texts[code] = texts;
    copyMember(definition.name, source, definition.name, code);
    for (const category of definition.categories) {
      copyMember(category.label, source, category.label, code);
      copyMember(category.stimuli, source, category.stimuli, code);
    }
    if (translated !== undefined || this.#writtenResultTexts.has(source)) this.writeResultTexts(code);
    return true;
  }

  /**
   * Removes a language, unless it is the only one. When the default
   * language goes, the first of the others, in the order of their codes,
   * takes its place. Every picture loses its description in that language.
   * @returns false when it is the only language or is not there.
   */
  removeLanguage(code) {
    const definition = this.#definition;
    if (!this.#hasLanguage(code) || Object.keys(definition.texts).length <= 1) return false;
    delete definition.texts[code];
    delete definition.name[code];
    for (const category of definition.categories) {
      delete category.label[code];
      delete category.stimuli[code];
    }
    for (const picture of Object.values(definition.pictures ?? {})) {
      if (member(picture.description, code) === undefined) continue;
      delete picture.description[code];
      if (Object.keys(picture.description).length === 0) delete picture.description;
    }
    this.#writtenResultTexts.delete(code);
    if (definition.defaultLanguage === code) definition.defaultLanguage = languagesOf(definition)[0];
    return true;
  }

  // Checking and saving

  /**
   * What is still to put right, in the order an editor shows its fields:
   * the language codes, by language the names, then the id, the version,
   * and by language each category's label and words and then the buttons,
   * and last the pictures whose name is a word. Each issue is a plain
   * object with a code of the cases' "issues" table and its place, for
   * example { code: "noLabel", category: 2, language: "en" }.
   */
  issues() {
    const definition = this.#definition;
    const languages = languagesOf(definition);
    const issues = [];
    for (const language of languages) {
      if (!isLanguageCode(language)) issues.push({ code: "invalidLanguage", language });
    }
    for (const language of languages) {
      const isDefault = language === definition.defaultLanguage;
      const noName = isDefault && isBlank(member(definition.name, language) ?? "");
      if (isBlank(definition.texts[language].title) || noName) issues.push({ code: "noName", language });
    }
    if (!isID(definition.id)) {
      issues.push({ code: "invalidID" });
    } else if (this.#canChangeID && this.#takenIDs.has(definition.id)) {
      issues.push({ code: "idTaken" });
    }
    if (isBlank(definition.version)) issues.push({ code: "noVersion" });
    for (const language of languages) {
      issues.push(...this.#categoryIssues(language));
      const texts = definition.texts[language];
      if (isBlank(texts.start) || isBlank(texts.continue)) issues.push({ code: "noButtonText", language });
    }
    const words = allWordsOf(definition);
    for (const picture of sortedKeys(definition.pictures)) {
      if (words.has(asCompared(picture))) issues.push({ code: "pictureNamedAsWord", picture });
    }
    return issues;
  }

  /** What is to put right in the labels and the words of one language. */
  #categoryIssues(language) {
    const issues = [];
    const listedBy = new Map(); // word -> place of the last category that lists it
    this.#definition.categories.forEach((category, index) => {
      const place = index + 1;
      if (isBlank(member(category.label, language) ?? "")) issues.push({ code: "noLabel", category: place, language });
      const words = member(category.stimuli, language) ?? [];
      const nothingToShow = words.length === 0 && (category.pictures ?? []).length === 0;
      if (nothingToShow || words.some(isBlank)) issues.push({ code: "noWords", category: place, language });
      for (const word of words) {
        const earlier = listedBy.get(asCompared(word));
        if (earlier === place) {
          issues.push({ code: "repeatedWord", word, category: place, language });
        } else if (earlier !== undefined) {
          issues.push({ code: "sharedWord", word, categories: [earlier, place], language });
        }
        listedBy.set(asCompared(word), place);
      }
    });
    return issues;
  }

  /**
   * Problems of the file that `issues` does not describe, as `problemsOf`
   * gives them. An editor cannot cause them; they would come from the test
   * the draft started from. Empty while there are issues.
   */
  otherProblems() {
    return this.issues().length === 0 ? problemsOf(this.cleanDefinition()) : [];
  }

  /** Whether the test can be saved: there are no issues and the file passes every check of a test file. */
  isReady() {
    return this.issues().length === 0 && this.otherProblems().length === 0;
  }

  /**
   * The definition as it will be saved, as a plain object of its own:
   * names, labels, words, the version and the licence without the spaces
   * around them, version 2 of the format with pictures and version 1 without.
   */
  cleanDefinition() {
    const clean = structuredClone(this.#definition);
    if (hasPictures(clean)) {
      clean.formatVersion = PICTURE_VERSION;
    } else {
      // A file of version 1 has no lists of pictures, not even empty ones.
      clean.formatVersion = 1;
      delete clean.pictures;
      for (const category of clean.categories) delete category.pictures;
    }
    clean.version = trimmed(clean.version);
    clean.license = trimmed(clean.license);
    clean.name = mapValues(clean.name, trimmed);
    for (const category of clean.categories) {
      category.label = mapValues(category.label, trimmed);
      category.stimuli = mapValues(category.stimuli, (words) => words.map(trimmed));
    }
    for (const texts of Object.values(clean.texts)) texts.title = trimmed(texts.title);
    for (const picture of Object.values(clean.pictures ?? {})) {
      if (picture.description === undefined) continue;
      const given = Object.keys(picture.description).length;
      const kept = Object.entries(mapValues(picture.description, trimmed)).filter(([, text]) => text !== "");
      // A picture that came with a description that holds nothing stays as it came.
      if (kept.length === 0 && given > 0) delete picture.description;
      else picture.description = Object.fromEntries(kept);
    }
    return clean;
  }

  /** The text of the file of the test, ready to be stored or shared. */
  fileText() {
    return fileText(this.cleanDefinition());
  }

  /** `wanted`, or `wanted-2`, `wanted-3`… when another test has it. */
  #freeID(wanted) {
    return firstFree(wanted === "" ? NEW_TEST_ID : wanted, (id) => this.#takenIDs.has(id));
  }
}

/** `base`, or the first of `base-2`, `base-3`… that is not taken. */
function firstFree(base, isTaken) {
  let name = base;
  for (let number = 2; isTaken(name); number += 1) name = `${base}-${number}`;
  return name;
}

function isPlaceIn(list, index) {
  return Number.isInteger(index) && index >= 0 && index < list.length;
}

function mapValues(object, change) {
  return Object.fromEntries(Object.entries(object).map(([key, value]) => [key, change(value)]));
}

/** Copies a member of one object to a member of another; when there is
 *  nothing to copy, the other is left without it. */
function copyMember(from, fromKey, to, toKey) {
  const value = member(from, fromKey);
  if (value === undefined) delete to[toKey];
  else to[toKey] = structuredClone(value);
}
