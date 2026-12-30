// The page of the test editor: it shows a test being written, hands every
// change to the rules in core/draft.js, and draws what they give back.
//
// Nothing about what a test is lives here. The page has two moves:
// `render` builds the form again, after a change of its shape (another
// language, a picture more or less, another test); `refresh` follows a
// change of a value, and updates what depends on it: the id that follows the
// name, the trial screen, the list of what is left to put right.

import { bytesFromBase64 } from "./core/base64.js";
import { languagesOf, pictureByteCount, readTestFile } from "./core/definition.js";
import { TestDraft, slug, wordsIn } from "./core/draft.js";
import { pictureFromFile } from "./picture-maker.js";
import { blockSides, blockSummary, drawTrial, stimuliOf } from "./preview.js";
import {
  bandRange, issueSentence, languageName, pictureRefusalSentence, problemSentence, roleName, shortTexts,
} from "./words.js";

// The files the apps share, beside this folder.
const shared = new URL("../../iat/", import.meta.url);

/** The tests that come with the apps. No other test may have their ids. */
const shipped = ["flowers-insects", "gender-career", "gender-science"];

/** Tests to start from, by their place among the shared files. */
const examples = [
  ["definitions/flowers-insects", "Flowers and insects (comes with the apps)"],
  ["definitions/gender-career", "Gender and career (comes with the apps)"],
  ["definitions/gender-science", "Gender and science (comes with the apps)"],
  ["examples/coffee-tea", "Coffee and tea"],
  ["examples/coffee-single-target", "Coffee, with one target"],
  ["examples/shapes-pictures", "Shapes, with pictures"],
];

const state = {
  templates: null,
  draft: null,
  /** The language whose texts the form shows. */
  language: "en",
  /** The block the trial screen shows, counted from 1, and which of its stimuli. */
  block: 1,
  place: 0,
  /** The name of the picture whose fields are open, or null. */
  openPicture: null,
  /** Whether something was changed since the test was started or downloaded. */
  changed: false,
  /** What follows the draft without being typed: { input, value() }. */
  followers: [],
  /** Functions that update a piece of the page from the draft. */
  watchers: [],
  /** A sentence for each category about pictures that were not added. */
  pictureNotices: new Map(),
};

const byID = (id) => document.getElementById(id);
const form = byID("form");

// Small tools for building the page

/** An element with attributes, listeners (`onclick`…) and children. */
function make(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === undefined || value === null || value === false) continue;
    if (name === "class") element.className = value;
    else if (name === "text") element.textContent = value;
    else if (name.startsWith("on")) element.addEventListener(name.slice(2), value);
    else if (name in element && name !== "list" && name !== "form") element[name] = value;
    else element.setAttribute(name, value === true ? "" : value);
  }
  element.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
  return element;
}

/**
 * A labelled field.
 * @param options.name     what `focusField` finds it by.
 * @param options.value    a function that reads the value from the draft.
 * @param options.onInput  called with the text at every change.
 * @param options.follows  true when the draft may change the value by itself
 *        (an id that follows a name): it is then kept in step while the
 *        field is not being typed in.
 */
function field({ label, name, value, hint, multiline, rows, id, disabled, follows, onInput, onChange }) {
  const input = make(multiline ? "textarea" : "input", {
    type: multiline ? undefined : "text",
    rows: multiline ? rows ?? 3 : undefined,
    class: id ? "is-id" : undefined,
    spellcheck: id ? false : undefined,
    autocapitalize: id ? "none" : undefined,
    disabled,
    "data-field": name,
    oninput: onInput && (() => { onInput(input.value); changed(); }),
    onchange: onChange && (() => { onChange(input.value, input); }),
  });
  input.value = value();
  if (follows) state.followers.push({ input, value });
  const hintElement = typeof hint === "function" ? make("span", { class: "hint" }) : hint && make("span", { class: "hint", text: hint });
  if (typeof hint === "function") watch(() => hint(hintElement));
  return make("label", { class: "field" }, make("span", { class: "field-label", text: label }), input, hintElement);
}

/** Runs a function now and at every refresh. */
function watch(update) {
  state.watchers.push(update);
  update();
}

function card(title, ...children) {
  return make("section", { class: "card" }, make("h2", { text: title }), ...children);
}

function folded(title, about, ...children) {
  const summary = make("summary", {}, title, make("small", { text: about }));
  return make("details", { class: "card" }, summary, ...children);
}

// The draft, and what the page shows of it

const definition = () => state.draft.definition;
const texts = () => definition().texts[state.language];

const pictureURLs = new WeakMap();
let madeURLs = [];

/** An address the browser can draw a picture of the test from. */
function pictureURL(name) {
  const picture = definition().pictures?.[name];
  if (!picture) return null;
  if (!pictureURLs.has(picture)) {
    const bytes = bytesFromBase64(picture.data);
    if (!bytes) return null;
    const url = URL.createObjectURL(new Blob([bytes], { type: picture.type }));
    pictureURLs.set(picture, url);
    madeURLs.push(url);
  }
  return pictureURLs.get(picture);
}

/** Starts the page on a draft. */
function start(draft, notice) {
  for (const url of madeURLs) URL.revokeObjectURL(url);
  madeURLs = [];
  state.draft = draft;
  state.language = draft.definition.defaultLanguage;
  state.place = 0;
  state.openPicture = null;
  state.changed = false;
  state.pictureNotices.clear();
  // The first block that shows targets and attributes together says most about the test.
  const blocks = draft.definition.blocks;
  const combined = blocks.findIndex((block) => blockSides(draft.definition, block).combined);
  state.block = combined >= 0 ? combined + 1 : 1;
  say(notice);
  render();
}

function say(notice) {
  const element = byID("notice");
  element.hidden = !notice;
  element.textContent = notice ?? "";
}

/** A value changed: the draft has it already. */
function changed() {
  state.changed = true;
  refresh();
}

function refresh() {
  for (const { input, value } of state.followers) {
    if (document.activeElement !== input && input.value !== value()) input.value = value();
  }
  for (const update of state.watchers) update();
  drawSide();
  // Checking a test full of pictures takes a moment: not at every letter.
  clearTimeout(refresh.timer);
  refresh.timer = setTimeout(drawStatus, 150);
}

// The form

function render() {
  state.followers = [];
  state.watchers = [];
  const draft = state.draft;
  const cards = [
    testCard(),
    languagesCard(),
    ...definition().categories.map((category, index) => categoryCard(index + 1)),
    referenceCard(),
    shortTextsCard(),
    instructionsCard(),
    resultTextsCard(),
  ];
  const open = new Set([...form.querySelectorAll("details[open]")].map((details) => details.dataset.part));
  form.replaceChildren(...cards);
  for (const details of form.querySelectorAll("details")) details.open = open.has(details.dataset.part);
  drawSide();
  drawStatus();
  return draft;
}

function testCard() {
  const draft = state.draft;
  const language = state.language;
  const several = languagesOf(definition()).length > 1;
  return card("The test",
    field({
      label: several ? `Name, in ${languageName(language)}` : "Name",
      name: "name",
      value: () => definition().name[language] ?? texts().title ?? "",
      hint: "Participants see it as the title of the test.",
      onInput: (text) => draft.setName(text, language),
    }),
    make("div", { class: "pair" },
      field({
        label: "Id",
        name: "id",
        id: true,
        follows: true,
        disabled: !draft.canChangeID,
        value: () => definition().id,
        hint: draft.canChangeID
          ? "What the data files call the test. It follows the name until you type one."
          : "What the data files call the test. It stays as it is: this is a test that exists.",
        onInput: (text) => draft.setID(text),
      }),
      field({
        label: "Version",
        name: "version",
        value: () => definition().version,
        hint: "Change it whenever the test changes: every saved session names the id and the version it ran.",
        onInput: (text) => draft.setVersion(text),
      })),
    field({
      label: several ? `What the test is about, in ${languageName(language)}` : "What the test is about",
      name: "about",
      value: () => texts().about ?? "",
      hint: "One sentence for the list of tests. Optional.",
      onInput: (text) => draft.setAbout(text, language),
    }),
    make("div", { class: "pair" },
      field({
        label: "Licence",
        name: "license",
        value: () => definition().license ?? "",
        hint: "Under which terms others may use the test: CC BY 4.0, CC0…",
        onInput: (text) => draft.setLicense(text),
      }),
      field({
        label: "Sources",
        name: "sources",
        multiline: true,
        rows: 2,
        value: () => (definition().sources ?? []).join("\n"),
        hint: "Where the words and the design come from, one on each line.",
        onInput: (text) => draft.setSources(text.split("\n").map((line) => line.trim()).filter(Boolean)),
      })),
  );
}

function languagesCard() {
  const draft = state.draft;
  const languages = languagesOf(definition());
  const refusal = make("span", { class: "refusal", role: "status", hidden: true });
  const code = make("input", {
    type: "text", maxLength: 3, spellcheck: false, autocapitalize: "none",
    "aria-label": "Code of the language to add", "data-field": "languages",
  });
  const add = () => {
    const wanted = code.value.trim().toLowerCase();
    if (!draft.addLanguage(wanted)) {
      refusal.hidden = false;
      refusal.textContent = languages.includes(wanted)
        ? `The test has ${languageName(wanted)} already.`
        : "A language is added by its code: two or three lowercase letters, such as en, it or de.";
      return;
    }
    state.language = wanted;
    state.changed = true;
    render();
  };
  code.addEventListener("keydown", (event) => {
    if (event.key === "Enter") { event.preventDefault(); add(); }
  });
  const remove = () => {
    if (!window.confirm(`Remove ${languageName(state.language)} and every text written in it?`)) return;
    draft.removeLanguage(state.language);
    state.language = definition().defaultLanguage;
    state.changed = true;
    render();
  };
  return card("Languages",
    make("p", { class: "hint", text: "A test can be given in several languages. The form shows one at a time; a new one starts as a copy, to translate." }),
    make("div", { class: "languages" }, ...languages.map((language) => make("button", {
      type: "button",
      class: "language",
      "aria-pressed": String(language === state.language),
      text: languageName(language) + (language === definition().defaultLanguage && languages.length > 1 ? " · default" : ""),
      onclick: () => { state.language = language; render(); },
    }))),
    make("div", { class: "language-add" }, code,
      make("button", { type: "button", class: "button", text: "Add a language", onclick: add }),
      languages.length > 1 && make("button", { type: "button", class: "button-plain", text: `Remove ${languageName(state.language)}`, onclick: remove })),
    refusal,
  );
}

function categoryCard(place) {
  const draft = state.draft;
  const language = state.language;
  const category = () => definition().categories[place - 1];
  const title = make("h2");
  watch(() => { title.textContent = (category().label[language] ?? "").trim() || roleName(definition(), category()); });
  const pictures = make("div");
  const section = make("section", { class: "card category", "data-category": place },
    make("p", { class: "role", text: roleName(definition(), category()) }),
    title,
    field({
      label: "Label",
      name: `label-${place}`,
      value: () => category().label[language] ?? "",
      hint: (element) => {
        element.replaceChildren("Shown at the top of the screen. In the data: ", make("code", { text: category().id }));
      },
      onInput: (text) => { draft.setLabel(text, place, language); show(place); },
    }),
    field({
      label: "Words",
      name: `words-${place}`,
      multiline: true,
      rows: 5,
      value: () => (category().stimuli[language] ?? []).join("\n"),
      hint: (element) => {
        const count = (category().stimuli[language] ?? []).length;
        element.textContent = `One on each line, or separated by commas. ${count === 1 ? "1 word" : `${count} words`} now.`;
      },
      onInput: (text) => { draft.setWords(wordsIn(text), place, language); show(place, wordsIn(text).at(-1)); },
    }),
    pictures,
  );
  drawPictures(pictures, place);

  // Pictures can be dropped on the card.
  section.addEventListener("dragover", (event) => {
    if (![...event.dataTransfer.types].includes("Files")) return;
    event.preventDefault();
    section.classList.add("is-dropping");
  });
  section.addEventListener("dragleave", () => section.classList.remove("is-dropping"));
  section.addEventListener("drop", (event) => {
    event.preventDefault();
    section.classList.remove("is-dropping");
    void addPictures([...event.dataTransfer.files], place);
  });
  return section;
}

/** The pictures of a category, the button that adds more, and the fields of the one that is open. */
function drawPictures(container, place) {
  const names = definition().categories[place - 1].pictures ?? [];
  const picker = make("input", {
    type: "file", accept: "image/*", multiple: true, hidden: true,
    onchange: () => { void addPictures([...picker.files], place); picker.value = ""; },
  });
  const notice = state.pictureNotices.get(place);
  const parts = [
    make("span", { class: "field-label", text: "Pictures" }),
    make("div", { class: "pictures" },
      ...names.map((name) => make("button", {
        type: "button",
        class: "picture",
        "aria-expanded": String(state.openPicture === name),
        "data-field": `picture-${name}`,
        onclick: () => { state.openPicture = state.openPicture === name ? null : name; render(); },
      }, make("img", { src: pictureURL(name) ?? "", alt: "" }), make("span", { text: name }))),
      make("button", { type: "button", class: "picture-add", text: "Add", "aria-label": "Add pictures", onclick: () => picker.click() }),
      picker),
    make("span", {
      class: "hint",
      text: "A category can show pictures, words, or both. A picture is made 720 pixels at most, upright, and loses what a camera wrote into it. Drop pictures here, or use Add.",
    }),
    notice && make("span", { class: "refusal", role: "status", text: notice }),
    names.includes(state.openPicture) && pictureEditor(state.openPicture),
  ];
  container.replaceChildren(...parts.filter(Boolean));
}

/** Nothing waits for this: what goes wrong is said next to the pictures. */
async function addPictures(files, place) {
  const draft = state.draft;
  const refused = [];
  try {
    for (const file of files) {
      const made = await pictureFromFile(file);
      if (draft !== state.draft) return; // another test was started meanwhile
      const why = made === null ? "unreadable" : draft.pictureRefusal(made.bytes);
      if (why !== null) {
        refused.push(pictureRefusalSentence(why, file.name));
        continue;
      }
      draft.addPicture(made.bytes, file.name.replace(/\.[^.]*$/, ""), place);
      state.changed = true;
    }
  } catch (error) {
    if (draft !== state.draft) return;
    refused.push(`The pictures could not all be added: ${error.message}`);
  }
  if (refused.length > 0) state.pictureNotices.set(place, refused.join(" "));
  else state.pictureNotices.delete(place);
  render();
}

function pictureEditor(name) {
  const draft = state.draft;
  const language = state.language;
  const picture = definition().pictures[name];
  const facts = make("span", { class: "hint" });
  const image = make("img", {
    src: pictureURL(name) ?? "",
    alt: picture.description?.[language] ?? name,
    onload: () => {
      const kind = picture.type === "image/png" ? "PNG" : "JPEG";
      const size = Math.max(1, Math.round(pictureByteCount(picture) / 1024));
      facts.textContent = `${image.naturalWidth} × ${image.naturalHeight} pixels, ${size} KB, ${kind}`;
    },
  });
  const inData = make("span", { class: "hint" });
  const sayName = (text) => {
    inData.replaceChildren("In the data: ", make("code", { text: slug(text) || "…" }), ". Lowercase letters, digits and hyphens.");
  };
  sayName(name);
  const refusal = make("span", { class: "refusal", role: "status", hidden: true });
  // The name is taken when the field is left, not at every letter: on the
  // way to "apple" the picture would be called "appl".
  const rename = (text) => {
    const renamed = draft.renamePicture(name, text);
    refusal.hidden = renamed !== null;
    if (renamed === null) {
      refusal.textContent = `This name cannot be used: it gives no name, or another picture or a word of the test has it. The picture is still called “${name}”.`;
    } else if (renamed !== name) {
      state.openPicture = renamed;
      state.changed = true;
      render();
    }
  };
  const nameInput = make("input", {
    type: "text", class: "is-id", spellcheck: false, autocapitalize: "none", "data-field": "picture-name",
    oninput: () => sayName(nameInput.value),
    onchange: () => rename(nameInput.value),
  });
  nameInput.value = name;
  return make("div", { class: "picture-editor" },
    make("div", {}, image, facts),
    make("div", {},
      make("label", { class: "field" }, make("span", { class: "field-label", text: "Name" }), nameInput, inData, refusal),
      field({
        label: "What it shows",
        name: "picture-description",
        value: () => definition().pictures[name]?.description?.[language] ?? "",
        hint: "A screen reader says it in place of the picture. Optional.",
        onInput: (text) => draft.setPictureDescription(text, name, language),
      }),
      make("button", {
        type: "button",
        class: "button",
        text: "Remove the picture",
        onclick: () => {
          draft.removePicture(name);
          state.openPicture = null;
          state.changed = true;
          render();
        },
      })),
  );
}

function referenceCard() {
  const draft = state.draft;
  const language = state.language;
  const select = (role) => {
    const control = make("select", {
      "aria-label": role === "target" ? "Target" : "Attribute",
      onchange: () => {
        draft.setReference(targetSelect.value, attributeSelect.value);
        changed();
      },
    });
    watch(() => {
      const wanted = definition().reference[role];
      control.replaceChildren(...definition().categories
        .filter((category) => category.role === role)
        .map((category) => make("option", {
          value: category.id,
          selected: category.id === wanted,
          text: (category.label[language] ?? "").trim() || roleName(definition(), category),
        })));
    });
    return control;
  };
  const targetSelect = select("target");
  const attributeSelect = select("attribute");
  return card("What a positive score means",
    make("p", { class: "hint", text: "The score, D, runs from about −2 to 2. Say which pairing a positive one stands for; the result texts are written to match." }),
    make("div", { class: "sentence" }, "A positive score: a stronger association of", targetSelect, "with", attributeSelect));
}

function shortTextsCard() {
  const draft = state.draft;
  const language = state.language;
  const part = folded("Buttons and short texts", "What the screens say around the test. They come filled in.",
    make("div", { class: "pair" }, ...shortTexts.map(([name, label]) => field({
      label,
      name: `text-${name}`,
      value: () => texts()[name] ?? "",
      onInput: (text) => draft.setText(text, name, language),
    }))));
  part.dataset.part = "texts";
  return part;
}

function instructionsCard() {
  const draft = state.draft;
  const language = state.language;
  const part = folded("Instructions before each block", "What a participant reads before each block starts. The blocks themselves are those of the kind of test.",
    ...definition().blocks.map((block, index) => field({
      label: `Block ${index + 1}`,
      name: `instructions-${index + 1}`,
      multiline: true,
      rows: 4,
      value: () => texts().instructions[index] ?? "",
      hint: (element) => { element.textContent = blockSummary(definition(), index + 1, language); },
      onInput: (text) => draft.setInstructions(text, index + 1, language),
    })));
  part.dataset.part = "instructions";
  return part;
}

function resultTextsCard() {
  const draft = state.draft;
  const language = state.language;
  const { thresholds } = definition().scoring;
  const how = make("p", { class: "hint" });
  watch(() => {
    if (draft.writtenResultTexts.has(language)) {
      how.replaceChildren("These are written from the labels and follow them. Change one, and they stay as you write them.");
    } else if (draft.canWriteResultTexts(language)) {
      how.replaceChildren("These are written by hand. ", make("button", {
        type: "button",
        class: "button-plain",
        text: "Write them again from the labels",
        onclick: () => { draft.writeResultTexts(language); changed(); },
      }));
    } else {
      how.replaceChildren(`These are written by hand: there is no pattern for ${languageName(language)}.`);
    }
  });
  const part = folded("Result texts", "The sentence that ends the result, one for each range of the score.",
    how,
    make("p", { class: "hint", text: `On the result screen: “${texts().yourScore ?? ""} 0.42 ${texts().whichSuggests ?? ""}…”` }),
    ...texts().interpretation.map((text, band) => field({
      label: bandRange(thresholds, band),
      name: `result-${band}`,
      multiline: true,
      rows: 2,
      follows: true,
      value: () => texts().interpretation[band] ?? "",
      onInput: (typed) => draft.setResultText(typed, band, language),
    })));
  part.dataset.part = "results";
  return part;
}

// The side: the trial screen, what is left, the download

/** Shows on the trial screen what is being written: a category, and a word of it. */
function show(place, word) {
  const category = definition().categories[place - 1];
  const shows = (block) => {
    const { left, right } = blockSides(definition(), block);
    return [...left, ...right].includes(category);
  };
  const blocks = definition().blocks;
  if (!shows(blocks[state.block - 1])) {
    const mixed = blocks.findIndex((block) => shows(block) && blockSides(definition(), block).combined);
    const any = blocks.findIndex(shows);
    if (mixed >= 0 || any >= 0) state.block = (mixed >= 0 ? mixed : any) + 1;
  }
  if (word === undefined) return;
  const stimuli = stimuliOf(definition(), blocks[state.block - 1], state.language);
  const found = stimuli.findIndex((stimulus) => stimulus.category === category && stimulus.word === word);
  if (found >= 0) state.place = found;
}

function drawSide() {
  if (!state.draft) return;
  const count = definition().blocks.length;
  state.block = Math.min(Math.max(1, state.block), count);
  drawTrial(byID("trial-screen"), {
    definition: definition(),
    language: state.language,
    blockNumber: state.block,
    place: state.place,
    pictureURL,
  });
  byID("block-summary").textContent = `Block ${state.block} of ${count} · ${definition().blocks[state.block - 1].trials} trials`;
  byID("block-steps").replaceChildren(...definition().blocks.map((block, index) => make("button", {
    type: "button",
    class: "block-step",
    text: String(index + 1),
    "aria-label": `Block ${index + 1}: ${blockSummary(definition(), index + 1, state.language)}`,
    "aria-pressed": String(index + 1 === state.block),
    onclick: () => { state.block = index + 1; state.place = 0; drawSide(); },
  })));
}

function drawStatus() {
  if (!state.draft) return;
  const draft = state.draft;
  const issues = draft.issues().map((issue) => issueSentence(issue, definition(), state.language));
  const others = draft.otherProblems().map((problem) => ({ text: problemSentence(problem), field: null }));
  const left = [...issues, ...others];
  const ready = left.length === 0;

  const status = document.querySelector(".status");
  status.classList.toggle("is-ready", ready);
  status.classList.toggle("is-waiting", !ready);
  byID("status-title").textContent = ready ? "Ready to download"
    : left.length === 1 ? "1 thing to put right" : `${left.length} things to put right`;
  byID("status-list").replaceChildren(...left.map((item) => make("li", {}, item.field
    ? make("button", { type: "button", class: "button-plain", text: item.text, onclick: () => focusField(item) })
    : item.text)));

  const download = byID("download");
  download.disabled = !ready;
  const facts = byID("file-facts");
  if (!ready) {
    facts.textContent = "The file can be downloaded when nothing is left to put right.";
    return;
  }
  const size = new Blob([draft.fileText()]).size;
  const weight = size < 1_048_576 ? `${Math.max(1, Math.round(size / 1024))} KB` : `${(size / 1_048_576).toFixed(1)} MB`;
  const version = draft.cleanDefinition().formatVersion;
  facts.replaceChildren(make("code", { class: "in-data", text: `${definition().id}.json` }),
    ` · ${weight} · version ${version} of the format${version === 2 ? ", because it has pictures" : ""}`);
}

/** Goes to the field that puts an issue right. */
function focusField({ field: name, language }) {
  if (language && language !== state.language && languagesOf(definition()).includes(language)) {
    state.language = language;
    render();
  }
  if (name.startsWith("picture-") && name !== "picture-name" && name !== "picture-description") {
    state.openPicture = name.slice("picture-".length);
    render();
    name = "picture-name";
  }
  const target = form.querySelector(`[data-field="${CSS.escape(name)}"]`);
  if (!target) return;
  const details = target.closest("details");
  if (details) details.open = true;
  target.scrollIntoView({ block: "center", behavior: "auto" });
  target.focus({ preventScroll: true });
}

function download() {
  const draft = state.draft;
  if (!draft.isReady()) return;
  const url = URL.createObjectURL(new Blob([draft.fileText()], { type: "application/json" }));
  const link = make("a", { href: url, download: `${draft.id}.json` });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
  state.changed = false;
  say(`${draft.id}.json was downloaded. Put it on the device, then in the app open the settings and choose “Import a test…”.`);
}

// Starting: a blank test, a file, an example

/** Asks before a test that was changed and not downloaded is left. */
function mayLeave() {
  return !state.changed || window.confirm("Leave the test you are writing? What you have not downloaded is lost.");
}

async function sharedFile(place) {
  const response = await fetch(new URL(`${place}.json`, shared));
  if (!response.ok) throw new Error(`${place}.json could not be loaded (${response.status}).`);
  return new Uint8Array(await response.arrayBuffer());
}

/** The pictures of a definition this browser cannot draw, as problems of the file. */
async function undrawablePictures(read) {
  const problems = [];
  for (const [name, picture] of Object.entries(read.pictures ?? {})) {
    try {
      const bitmap = await createImageBitmap(new Blob([bytesFromBase64(picture.data)], { type: picture.type }));
      bitmap.close();
    } catch {
      problems.push({ code: "unreadablePicture", picture: name });
    }
  }
  return problems;
}

/** Reads a test file or a study file; shows what is wrong with it, or answers what was read. */
async function read(bytes, fileName) {
  const result = readTestFile(bytes);
  const problems = result.problems.length > 0 ? result.problems : await undrawablePictures(result.definition);
  if (problems.length === 0) return result;
  byID("report-title").textContent = "This file cannot be used as it is";
  byID("report-lede").textContent = `${fileName} would be refused by the apps, for ${problems.length === 1 ? "this reason" : "these reasons"}:`;
  byID("report-list").replaceChildren(...problems.map((problem) => make("li", { text: problemSentence(problem) })));
  byID("report-actions").replaceChildren(make("button", { type: "submit", class: "button button-primary", text: "Close" }));
  byID("report-dialog").showModal();
  return null;
}

/** Nothing waits for this: a file the browser cannot read is said on the page. */
async function openFile(file) {
  if (!mayLeave()) return;
  let result;
  try {
    result = await read(new Uint8Array(await file.arrayBuffer()), `“${file.name}”`);
  } catch (error) {
    say(`“${file.name}” could not be read: ${error.message}`);
    return;
  }
  if (result === null) return;
  const { definition: read_, study } = result;
  const name = read_.name[read_.defaultLanguage] ?? read_.id;
  const options = { templates: state.templates, takenIDs: shipped };
  if (shipped.includes(read_.id)) {
    start(TestDraft.copyOf(read_, options),
      `“${name}” comes with the apps, so this is a copy of it with an id of its own.`);
  } else {
    start(TestDraft.editing(read_, options), study
      ? `“${file.name}” is a study file and passes every check. This is the test inside it: the study's own settings are not kept by this page yet, and what you download is a test file.`
      : `“${name}” passes every check. You are changing it in place: its id stays, so give it a new version when you change what participants see.`);
  }
}

async function startFromExample(place) {
  if (!place || !mayLeave()) return;
  try {
    const result = await read(await sharedFile(place), "The example");
    if (result === null) return;
    const name = result.definition.name[result.definition.defaultLanguage];
    start(TestDraft.copyOf(result.definition, { templates: state.templates, takenIDs: shipped }),
      `A copy of “${name}”, to change into a test of your own.`);
  } catch (error) {
    say(error.message);
  }
}

function startNew() {
  const dialog = byID("new-dialog");
  dialog.returnValue = "";
  dialog.showModal();
}

byID("new-dialog").addEventListener("close", (event) => {
  if (event.target.returnValue !== "start" || !mayLeave()) return;
  const kind = event.target.querySelector("input[name=kind]:checked").value;
  const language = byID("new-language").value.trim().toLowerCase() || "en";
  start(TestDraft.blank(kind, language, { templates: state.templates, takenIDs: shipped }));
});

byID("new-test").addEventListener("click", startNew);
byID("open-file").addEventListener("click", () => byID("file-input").click());
byID("file-input").addEventListener("change", (event) => {
  const [file] = event.target.files;
  event.target.value = "";
  if (file) void openFile(file);
});
byID("examples").append(...examples.map(([place, name]) => make("option", { value: place, text: name })));
byID("examples").addEventListener("change", (event) => {
  const place = event.target.value;
  event.target.value = "";
  void startFromExample(place);
});
byID("download").addEventListener("click", download);
byID("trial-screen").addEventListener("click", () => { state.place += 1; drawSide(); });
form.addEventListener("submit", (event) => event.preventDefault());
window.addEventListener("beforeunload", (event) => {
  if (state.changed) event.preventDefault();
});

// A test file dropped anywhere outside a category is opened.
document.addEventListener("dragover", (event) => {
  if ([...event.dataTransfer.types].includes("Files")) event.preventDefault();
});
document.addEventListener("drop", (event) => {
  if (event.defaultPrevented) return;
  event.preventDefault();
  const [file] = event.dataTransfer.files;
  if (file && /\.json$/i.test(file.name)) void openFile(file);
});

async function begin() {
  try {
    const decode = (bytes) => JSON.parse(new TextDecoder().decode(bytes));
    const [standard, singleTarget] = await Promise.all(["templates/standard", "templates/single-target"].map(sharedFile));
    state.templates = { standard: decode(standard), "single-target": decode(singleTarget) };
    start(TestDraft.blank("standard", "en", { templates: state.templates, takenIDs: shipped }));
  } catch (error) {
    form.replaceChildren(make("p", { class: "refusal", text: `The page could not start: ${error.message}` }));
  }
}

void begin();
