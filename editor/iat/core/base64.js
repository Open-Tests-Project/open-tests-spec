// Base64 as the test file asks for it (RFC 4648): only the 64 characters
// A–Z, a–z, 0–9, + and /, in groups of four, the last group padded with "=",
// with no line break or space. The rule is on the text, so that every app
// refuses the same files; `atob` is more forgiving and is not used.
//
// A picture is up to a megabyte, and an editor asks at every letter typed.
// So the text is read one character code at a time into an array of bytes:
// no pattern over the whole text, and no text built up piece by piece.

const CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
const PADDING = "=".charCodeAt(0);

/** For each character code below 128: the six bits it stands for, or -1. */
const BITS_OF = new Int8Array(128).fill(-1);
for (let index = 0; index < CHARACTERS.length; index += 1) {
  BITS_OF[CHARACTERS.charCodeAt(index)] = index;
}

/**
 * How many "=" end the text (0, 1 or 2), or -1 when the text is not base64
 * as the format asks for it.
 */
function paddingOf(text) {
  const length = text.length;
  if (length % 4 !== 0) return -1;
  // Only the last two characters may be "=", and nothing follows one.
  let padding = 0;
  if (length > 0 && text.charCodeAt(length - 1) === PADDING) {
    padding = text.charCodeAt(length - 2) === PADDING ? 2 : 1;
  }
  for (let index = 0; index < length - padding; index += 1) {
    const code = text.charCodeAt(index);
    if (code >= 128 || BITS_OF[code] < 0) return -1;
  }
  return padding;
}

/** How many bytes a base64 text holds; -1 when it is not base64. */
export function base64ByteCount(text) {
  const padding = paddingOf(text);
  return padding < 0 ? -1 : (text.length / 4) * 3 - padding;
}

/** The bytes a base64 text holds, as a Uint8Array; null when it is not base64. */
export function bytesFromBase64(text) {
  const padding = paddingOf(text);
  if (padding < 0) return null;
  // Every group of four characters gives three bytes; a padded last group
  // gives one or two, and the rest of its three is cut off at the end.
  const bytes = new Uint8Array((text.length / 4) * 3);
  const bits = (index) => {
    const code = text.charCodeAt(index);
    return code === PADDING ? 0 : BITS_OF[code];
  };
  let at = 0;
  for (let index = 0; index < text.length; index += 4) {
    const group = (bits(index) << 18) | (bits(index + 1) << 12) | (bits(index + 2) << 6) | bits(index + 3);
    bytes[at] = group >> 16;
    bytes[at + 1] = (group >> 8) & 255;
    bytes[at + 2] = group & 255;
    at += 3;
  }
  // Bits that a padded group has to spare are not looked at, as on iOS.
  return bytes.subarray(0, bytes.length - padding);
}

/** The base64 text of some bytes (a Uint8Array), with its padding. */
export function base64FromBytes(bytes) {
  const codes = new Uint8Array(Math.ceil(bytes.length / 3) * 4);
  let at = 0;
  for (let index = 0; index < bytes.length; index += 3) {
    const inGroup = Math.min(3, bytes.length - index);
    const group = (bytes[index] << 16) | ((bytes[index + 1] ?? 0) << 8) | (bytes[index + 2] ?? 0);
    codes[at] = CHARACTERS.charCodeAt(group >> 18);
    codes[at + 1] = CHARACTERS.charCodeAt((group >> 12) & 63);
    codes[at + 2] = inGroup > 1 ? CHARACTERS.charCodeAt((group >> 6) & 63) : PADDING;
    codes[at + 3] = inGroup > 2 ? CHARACTERS.charCodeAt(group & 63) : PADDING;
    at += 4;
  }
  return new TextDecoder().decode(codes);
}
