// Small rules about texts that the test file and the editor share: what counts
// as empty, what an id looks like, the id made from a name, the words of a
// typed list.
//
// The iOS app is the model. Where it relies on what Swift means by "space" or
// by "the same text", the same meaning is written out here, so that a file
// one app accepts is not refused by the other.

// The shared description names the two sets, and every app has the same:
// a space is a tab, a character of the Unicode category Zs, or the
// zero-width space U+200B; a line break is one of U+000A to U+000D, U+0085,
// U+2028 and U+2029. Nothing else: not U+FEFF, not the separators U+001C to
// U+001F. JavaScript's own \s and trim() draw the line elsewhere.

/** A space or a tab, but not a line break. */
function isSpace(character) {
  return /[\p{Zs}\t\u200B]/u.test(character);
}

/** A space, a tab or a line break. */
function isSpaceOrLineBreak(character) {
  return isSpace(character) || /[\n\u000B\f\r\u0085\u2028\u2029]/.test(character);
}

function trimmedWhere(text, isAround) {
  let start = 0;
  let end = text.length;
  while (start < end && isAround(text[start])) start += 1;
  while (end > start && isAround(text[end - 1])) end -= 1;
  return text.slice(start, end);
}

/** The text without the spaces and line breaks around it. */
export function trimmed(text) {
  return trimmedWhere(text, isSpaceOrLineBreak);
}

/** The text without the spaces around it; line breaks stay. */
export function withoutSpacesAround(text) {
  return trimmedWhere(text, isSpace);
}

/** Empty, or only spaces and line breaks. */
export function isBlank(text) {
  return trimmed(text) === "";
}

/** 1 to 64 lowercase letters, digits or hyphens, starting with a letter or
 *  a digit: the id of a test, of a category, the name of a picture. */
export function isID(text) {
  return /^[a-z0-9][a-z0-9-]{0,63}$/.test(text);
}

/** Two or three lowercase letters, such as "en" or "it". */
export function isLanguageCode(text) {
  return /^[a-z]{2,3}$/.test(text);
}

/**
 * The form in which two words are compared. "é" can be stored as one
 * character or as "e" followed by an accent; the two look the same on the
 * screen and the iOS app takes them for the same word, so they are the same
 * word here too.
 */
export function asCompared(word) {
  return word.normalize("NFC");
}

/**
 * The id made from a name or a label: lowercase letters without their
 * accents, digits, and one hyphen for whatever lies between them.
 * "Tè e caffè" gives "te-e-caffe"; a name without letters or digits gives "".
 *
 * A letter that is not a plain letter with an accent (ø, ł, æ) is left out
 * like any other sign. The iOS app first turns other scripts into Latin
 * letters with a function of its system, so a name in Cyrillic gives an id
 * there and none here; the shared cases leave that open ("not among the
 * cases"), and it is not imitated.
 *
 * The id stops at the first letter that brings it to `longest` characters.
 * When that letter comes after a gap, the hyphen and the letter are added
 * together and the id is one character longer, as on iOS.
 */
export function slug(text, longest = 56) {
  // ß does not come apart into letters as ﬁ or é do; it is written "ss".
  const plain = text.toLowerCase().replaceAll("ß", "ss").normalize("NFKD");
  let made = "";
  let gap = false;
  for (const character of plain) {
    if (/\p{M}/u.test(character)) continue; // an accent taken off its letter
    if (/[a-z0-9]/.test(character)) {
      if (gap && made !== "") made += "-";
      made += character;
      gap = false;
    } else {
      gap = true;
    }
    if (made.length >= longest) break;
  }
  return made;
}

/** The words of a list someone typed or pasted: one on each line, or
 *  separated by commas or semicolons, without the spaces around them. */
export function wordsIn(text) {
  return text
    .split(/[\n\r\u000B\f\u0085\u2028\u2029,;]/)
    .map(withoutSpacesAround)
    .filter((word) => word !== "");
}

/**
 * The member of a JSON object, or undefined when it has none of that name.
 * Plain `object[key]` also finds what every JavaScript object has, such as
 * "constructor", which a picture or a language could happen to be called.
 */
export function member(object, key) {
  return object != null && Object.hasOwn(object, key) ? object[key] : undefined;
}

/** The keys of a JSON object in the order of their characters. */
export function sortedKeys(object) {
  return Object.keys(object ?? {}).sort();
}
