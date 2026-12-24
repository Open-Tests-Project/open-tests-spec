// The rule that turns a picked picture into a test's picture, without a
// browser: the drawing is played by a function that says how much each
// encoding would weigh at each size.

import assert from "node:assert/strict";
import test from "node:test";

import { isPNG, maxBytes, pictureFile } from "../picture-maker.js";

/** A picture whose PNG and JPEG weigh so many bytes for each pixel of its side. */
function picture({ opaque = true, pngPerPixel, jpegPerPixel, asked = [] }) {
  return async (side) => {
    asked.push(side);
    return {
      width: side,
      height: Math.round(side / 2),
      opaque,
      encode: async (type) => new Uint8Array(side * (type === "image/png" ? pngPerPixel : jpegPerPixel)),
    };
  };
}

test("a photo becomes a JPEG of 720 pixels", async () => {
  const made = await pictureFile(false, picture({ pngPerPixel: 900, jpegPerPixel: 100 }));
  assert.deepEqual([made.type, made.width, made.height, made.bytes.length], ["image/jpeg", 720, 360, 72_000]);
});

test("a drawing that came as a PNG stays a PNG", async () => {
  const made = await pictureFile(true, picture({ pngPerPixel: 40, jpegPerPixel: 30 }));
  assert.equal(made.type, "image/png");
});

test("a photo that came as a PNG becomes a JPEG", async () => {
  const made = await pictureFile(true, picture({ pngPerPixel: 301, jpegPerPixel: 100 }));
  assert.equal(made.type, "image/jpeg");
});

test("a PNG three times its JPEG is still kept", async () => {
  const made = await pictureFile(true, picture({ pngPerPixel: 300, jpegPerPixel: 100 }));
  assert.equal(made.type, "image/png");
});

test("a see-through picture stays a PNG whatever it came as", async () => {
  const made = await pictureFile(false, picture({ opaque: false, pngPerPixel: 500, jpegPerPixel: 1 }));
  assert.equal(made.type, "image/png");
});

test("a picture that is too heavy is made smaller by quarters until it fits", async () => {
  const asked = [];
  const made = await pictureFile(false, picture({ pngPerPixel: 9000, jpegPerPixel: 2500, asked }));
  assert.deepEqual(asked, [720, 540, 405]);
  assert.equal(made.width, 405);
  assert.ok(made.bytes.length <= maxBytes);
});

test("a see-through picture that never fits gives no file", async () => {
  const asked = [];
  const made = await pictureFile(false, picture({ opaque: false, pngPerPixel: 40_000, jpegPerPixel: 1, asked }));
  assert.equal(made, null);
  assert.equal(asked.at(-1), 39, "the last size tried is the last one of at least 32 pixels");
});

test("what cannot be read gives no file", async () => {
  assert.equal(await pictureFile(false, async () => null), null);
});

test("a PNG is known by its first eight bytes", () => {
  assert.equal(isPNG(Uint8Array.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0])), true);
  assert.equal(isPNG(Uint8Array.from([0xff, 0xd8, 0xff])), false);
});
