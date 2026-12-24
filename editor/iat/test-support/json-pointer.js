// JSON Pointers (RFC 6901), as the shared cases use them to name a place in
// a file: "/categories/0/label/en". For the tests only.

/** The steps of a pointer: "/a/0" gives ["a", "0"]. */
export function steps(pointer) {
  if (pointer === "") return [];
  if (!pointer.startsWith("/")) throw new Error(`not a JSON Pointer: ${pointer}`);
  return pointer.slice(1).split("/").map((step) => step.replaceAll("~1", "/").replaceAll("~0", "~"));
}

function hasStep(document, step) {
  if (Array.isArray(document)) return /^\d+$/.test(step) && Number(step) < document.length;
  return typeof document === "object" && document !== null && Object.hasOwn(document, step);
}

function follow(document, path, pointer) {
  let value = document;
  for (const step of path) {
    if (!hasStep(value, step)) throw new Error(`nothing at ${pointer}`);
    value = value[step];
  }
  return value;
}

/** The value at a pointer; an error when nothing is there. */
export function valueAt(document, pointer) {
  return follow(document, steps(pointer), pointer);
}

/** Whether the document has anything at the pointer (null counts: it is a value). */
export function isThere(document, pointer) {
  try {
    valueAt(document, pointer);
    return true;
  } catch {
    return false;
  }
}

/** The list or the object a pointer's last step is taken in, and that step. */
function parentAndLastStep(document, pointer) {
  const path = steps(pointer);
  if (path.length === 0) throw new Error("a change needs a pointer into the document");
  const last = path.pop();
  return { parent: follow(document, path, pointer), last };
}

/** Puts a value at a pointer: replaces what is there, adds a member to an
 *  object, or adds an item at the end of a list. */
export function setAt(document, pointer, value) {
  const { parent, last } = parentAndLastStep(document, pointer);
  if (Array.isArray(parent)) {
    if (!/^\d+$/.test(last) || Number(last) > parent.length) throw new Error(`no place in the list at ${pointer}`);
    parent[Number(last)] = value;
  } else if (typeof parent === "object" && parent !== null) {
    // Not `parent[last] = value`: a member may be called "__proto__".
    Object.defineProperty(parent, last, { value, writable: true, enumerable: true, configurable: true });
  } else {
    throw new Error(`nothing to put a member in at ${pointer}`);
  }
}

/** Takes away the member or the item at a pointer. */
export function removeAt(document, pointer) {
  if (!isThere(document, pointer)) throw new Error(`nothing to remove at ${pointer}`);
  const { parent, last } = parentAndLastStep(document, pointer);
  if (Array.isArray(parent)) parent.splice(Number(last), 1);
  else delete parent[last];
}
