// The trial screen in small: the test being written, as a participant will
// see it in the apps.
//
// It is drawn with the colours of the instrument (design/open-tests.tokens.json),
// which are light on every device, like the trial screen itself. It shows one
// block at a time, with the file's own sides: an app may swap them for each
// session, as the test's counterbalancing says.

const slots = ["T1", "T2", "A1", "A2"];

/** The category in each slot, in the order of the file. A single target leaves T2 empty. */
export function categoriesBySlot(definition) {
  const targets = definition.categories.filter((category) => category.role === "target");
  const attributes = definition.categories.filter((category) => category.role === "attribute");
  return { T1: targets[0], T2: targets[1], A1: attributes[0], A2: attributes[1] };
}

/** What one block shows: the categories of each side, and whether it mixes targets and attributes. */
export function blockSides(definition, block) {
  const bySlot = categoriesBySlot(definition);
  const side = (names) => names.filter((name) => slots.includes(name)).map((name) => bySlot[name]).filter(Boolean);
  const left = side(block.left);
  const right = side(block.right);
  const roles = new Set([...left, ...right].map((category) => category.role));
  return { left, right, combined: roles.size > 1 };
}

/**
 * Everything a block can show in a language, in turn: a word of the first
 * category, of the second, and so on, so that a few clicks show every
 * category. Each is { category, word } or { category, picture }.
 */
export function stimuliOf(definition, block, language) {
  const { left, right } = blockSides(definition, block);
  const lists = [...left, ...right].map((category) => [
    ...(category.stimuli[language] ?? []).filter((word) => word.trim() !== "").map((word) => ({ category, word })),
    ...(category.pictures ?? []).map((picture) => ({ category, picture })),
  ]);
  const longest = Math.max(0, ...lists.map((list) => list.length));
  const inTurn = [];
  for (let place = 0; place < longest; place += 1) {
    for (const list of lists) if (list[place]) inTurn.push(list[place]);
  }
  return inTurn;
}

function element(tag, className, text) {
  const made = document.createElement(tag);
  if (className) made.className = className;
  if (text !== undefined) made.textContent = text;
  return made;
}

/**
 * Draws the trial screen of a block into `screen`.
 * @param view.pictureURL  gives the address of a picture of the test by its name.
 * @param view.place       which of the block's stimuli to show; it wraps around.
 */
export function drawTrial(screen, { definition, language, blockNumber, place, pictureURL }) {
  const block = definition.blocks[blockNumber - 1];
  const texts = definition.texts[language] ?? {};
  screen.replaceChildren();
  if (!block) return;

  const { left, right, combined } = blockSides(definition, block);
  const labelsOf = (categories, sideName) => {
    const column = element("div", `trial-labels trial-labels-${sideName}`);
    categories.forEach((category, index) => {
      if (index > 0) column.append(element("span", "trial-or", texts.or ?? "or"));
      const label = (category.label[language] ?? "").trim();
      const shown = element("span", "trial-label", label || (category.role === "target" ? "Target" : "Attribute"));
      if (!label) shown.classList.add("is-missing");
      if (combined && category.role === "attribute") shown.classList.add("is-attribute");
      column.append(shown);
    });
    return column;
  };

  const top = element("div", "trial-top");
  top.append(labelsOf(left, "left"), labelsOf(right, "right"));

  const middle = element("div", "trial-middle");
  const stimuli = stimuliOf(definition, block, language);
  const stimulus = stimuli.length > 0 ? stimuli[place % stimuli.length] : null;
  if (stimulus === null) {
    middle.append(element("span", "trial-stimulus is-missing", "a word"));
  } else if (stimulus.picture !== undefined) {
    const picture = element("img", "trial-picture");
    picture.src = pictureURL(stimulus.picture) ?? "";
    const description = definition.pictures?.[stimulus.picture]?.description ?? {};
    picture.alt = description[language] ?? description[definition.defaultLanguage] ?? stimulus.picture;
    middle.append(picture);
  } else {
    const word = element("span", "trial-stimulus", stimulus.word);
    if (combined && stimulus.category.role === "attribute") word.classList.add("is-attribute");
    middle.append(word);
  }

  const answers = element("div", "trial-answers");
  answers.append(element("span", "trial-answer", texts.left ?? ""), element("span", "trial-answer", texts.right ?? ""));

  const counter = element("span", "trial-counter", `${blockNumber}/${definition.blocks.length}`);
  screen.append(counter, top, middle, answers);
}

/** One line that says what a block is, for lists: "Flowers or Pleasant · Insects or Unpleasant · 20 trials". */
export function blockSummary(definition, blockNumber, language) {
  const block = definition.blocks[blockNumber - 1];
  const { left, right } = blockSides(definition, block);
  const or = ` ${definition.texts[language]?.or ?? "or"} `;
  const names = (categories) => categories
    .map((category) => (category.label[language] ?? "").trim() || category.id).join(or);
  return `${names(left)} · ${names(right)} · ${block.trials} trials`;
}
