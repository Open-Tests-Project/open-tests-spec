// Writes the page's colours and sizes as CSS custom properties, from the
// design tokens the apps share (../../../design/open-tests.tokens.json).
//
//     node editor/iat/tools/tokens-css.js      writes editor/iat/tokens.css
//
// The page has no build step, so tokens.css is kept in the repository, and
// a test holds it to what this file gives: a value is changed in the tokens
// file, this is run, and both are committed together.
//
// A token becomes a property named by its path: instrument.page is
// --instrument-page. A role with a `light` and a `dark` token becomes one
// property, --project-iat-accent, that follows the device.

const header = `/* Made by tools/tokens-css.js from design/open-tests.tokens.json. Not edited by hand. */`;

/** A colour token's value as CSS. */
function cssColour(value) {
  if (value.alpha === undefined || value.alpha === 1) return value.hex;
  const [red, green, blue] = value.components.map((part) => Math.round(part * 255));
  return `rgb(${red} ${green} ${blue} / ${value.alpha})`;
}

function cssValue(token, type) {
  const value = token.$value;
  if (type === "color") return cssColour(value);
  if (type === "dimension") return `${value.value}${value.unit}`;
  if (type === "number") return String(value);
  throw new Error(`tokens-css does not know the type ${type}`);
}

/** Every token of a group as { path, token, type }, in the order of the file. */
function* tokensOf(group, path = [], inherited = undefined) {
  const type = group.$type ?? inherited;
  for (const [name, member] of Object.entries(group)) {
    if (name.startsWith("$")) continue;
    if (member.$value !== undefined) {
      yield { path: [...path, name], token: member, type: member.$type ?? type };
    } else {
      yield* tokensOf(member, [...path, name], type);
    }
  }
}

/** The CSS text for a tokens document. */
export function cssFromTokens(document) {
  const always = [];
  const dark = [];
  for (const { path, token, type } of tokensOf(document)) {
    const scheme = path.at(-1);
    const follows = scheme === "light" || scheme === "dark";
    const name = `--${(follows ? path.slice(0, -1) : path).join("-")}`;
    const line = `  ${name}: ${cssValue(token, type)};`;
    (scheme === "dark" ? dark : always).push(line);
  }
  return [
    header,
    ":root {",
    ...always,
    "}",
    "@media (prefers-color-scheme: dark) {",
    "  :root {",
    ...dark.map((line) => `  ${line}`),
    "  }",
    "}",
    "",
  ].join("\n");
}

// Run as a program: write the file next to the page.
if (typeof process !== "undefined" && process.argv[1] && import.meta.url.endsWith("/tools/tokens-css.js")
    && process.argv[1].endsWith("tokens-css.js")) {
  const { readFileSync, writeFileSync } = await import("node:fs");
  const tokens = new URL("../../../design/open-tests.tokens.json", import.meta.url);
  const css = new URL("../tokens.css", import.meta.url);
  writeFileSync(css, cssFromTokens(JSON.parse(readFileSync(tokens, "utf8"))));
  console.log("wrote editor/iat/tokens.css");
}
