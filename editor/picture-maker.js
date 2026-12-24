// Turns a picture a researcher picks into the file a test keeps.
//
// The same rule as the iOS app's (PictureMaker in iat-ios): a PNG or a JPEG
// of at most a megabyte, at most 720 pixels on its longer side, upright, in
// sRGB, and without what a camera writes into a file (the place, the device,
// the time). A picture with transparency and a drawing stay PNG; a photo
// becomes a JPEG, also when it came as a PNG, which would weigh many times
// more.
//
// The rule is `pictureFile`, which draws nothing itself: it is handed a
// function that draws the picture at a size and encodes it, so that the rule
// can be tested without a browser. `drawnInBrowser` is that function for a
// page.

/** The longer side of a picture made here, in pixels. */
export const maxPixels = 720;

/** The most bytes a picture of a test may have. */
export const maxBytes = 1_048_576;

/** How good a JPEG is asked for, from 0 to 1. */
export const jpegQuality = 0.85;

const pngSignature = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

/** Whether a file begins as a PNG does. */
export function isPNG(bytes) {
  return bytes.length >= pngSignature.length && pngSignature.every((byte, place) => bytes[place] === byte);
}

/**
 * The file to keep for a picked picture, or null when it cannot be read or
 * cannot be made small enough.
 *
 * `draw(side)` draws the picture no larger than `side` pixels on its longer
 * side and answers null, or
 * `{ width, height, opaque, encode(type) }`, where `encode("image/png")` and
 * `encode("image/jpeg")` give the bytes of the file, or null.
 *
 * Answers `{ bytes, type, width, height }`.
 */
export async function pictureFile(cameAsPNG, draw, limits = {}) {
  const most = limits.maxBytes ?? maxBytes;
  let side = limits.maxPixels ?? maxPixels;
  while (side >= 32) {
    const drawn = await draw(side);
    if (!drawn) return null;
    const made = (bytes, type) => ({ bytes, type, width: drawn.width, height: drawn.height });

    // Transparency does not survive a JPEG, so a see-through picture has none.
    const jpeg = drawn.opaque ? await drawn.encode("image/jpeg") : null;
    if (cameAsPNG || !drawn.opaque) {
      const png = await drawn.encode("image/png");
      // A photo saved as a PNG weighs several times its JPEG; a drawing does not.
      const worthKeeping = png && (!jpeg || png.length <= 3 * jpeg.length);
      if (worthKeeping && png.length <= most) return made(png, "image/png");
    }
    if (jpeg && jpeg.length <= most) return made(jpeg, "image/jpeg");
    side = Math.floor((side * 3) / 4);
  }
  return null;
}

/**
 * For a page: the `draw` of `pictureFile` for a file the researcher picked.
 * The browser reads the picture upright (it follows the camera's note of how
 * the device was held) and a canvas holds only pixels, in sRGB, so nothing a
 * camera wrote about the place or the device is carried over.
 */
export function drawnInBrowser(file) {
  return async function draw(side) {
    let picture;
    try {
      picture = await createImageBitmap(file, { imageOrientation: "from-image" });
    } catch {
      return null;
    }
    // Never enlarged: a small picture keeps its size.
    const scale = Math.min(1, side / Math.max(picture.width, picture.height));
    const width = Math.max(1, Math.round(picture.width * scale));
    const height = Math.max(1, Math.round(picture.height * scale));
    const canvas = Object.assign(document.createElement("canvas"), { width, height });
    const context = canvas.getContext("2d", { colorSpace: "srgb" });
    context.imageSmoothingQuality = "high";
    context.drawImage(picture, 0, 0, width, height);
    picture.close();

    const pixels = context.getImageData(0, 0, width, height).data;
    let opaque = true;
    for (let place = 3; place < pixels.length; place += 4) {
      if (pixels[place] !== 255) { opaque = false; break; }
    }
    const encode = (type) => new Promise((resolve) => {
      canvas.toBlob(async (blob) => {
        // A browser that cannot write the type answers with a PNG instead.
        if (!blob || blob.type !== type) return resolve(null);
        resolve(new Uint8Array(await blob.arrayBuffer()));
      }, type, jpegQuality);
    });
    return { width, height, opaque, encode };
  };
}

/** The file to keep for a file the researcher picked in a page, or null. */
export async function pictureFromFile(file) {
  const start = new Uint8Array(await file.slice(0, pngSignature.length).arrayBuffer());
  return pictureFile(isPNG(start), drawnInBrowser(file));
}
