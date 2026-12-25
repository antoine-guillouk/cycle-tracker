// Draws the Home Screen icons into public/. Run from web/: `npm run icons`.
//
// The icon is deliberately plain: one grey ring on a dark square, with no phase colour, so that it
// says nothing about what the app shows. The square is opaque and fills the whole image: iOS rounds
// the corners itself and paints transparent pixels black.
//
// No dependency: a PNG is a few chunks around zlib-compressed rows, and Node has zlib.

import { writeFileSync } from "node:fs";
import { crc32, deflateSync } from "node:zlib";

const BACKGROUND = [0x22, 0x23, 0x26];
const RING = [0xc9, 0xcb, 0xd1];
// As fractions of the icon's side. The ring stays well inside the area iOS keeps after rounding.
const RADIUS = 0.29;
const THICKNESS = 0.085;

const ICONS = [
  ["apple-touch-icon.png", 180],
  ["icon-192.png", 192],
  ["icon-512.png", 512],
];

/** How much of the pixel centred on (x, y) the ring covers, from 0 to 1, with soft edges. */
function coverage(x, y, size) {
  const fromCentre = Math.hypot(x - size / 2, y - size / 2);
  const fromRing = Math.abs(fromCentre - RADIUS * size) - (THICKNESS * size) / 2;
  return Math.min(1, Math.max(0, 0.5 - fromRing));
}

function pixels(size) {
  // Each row starts with a filter byte (0: none), then three bytes per pixel.
  const rows = Buffer.alloc(size * (1 + size * 3));
  for (let y = 0; y < size; y++) {
    const row = y * (1 + size * 3);
    for (let x = 0; x < size; x++) {
      const ring = coverage(x + 0.5, y + 0.5, size);
      for (let channel = 0; channel < 3; channel++) {
        const mixed = BACKGROUND[channel] + (RING[channel] - BACKGROUND[channel]) * ring;
        rows[row + 1 + x * 3 + channel] = Math.round(mixed);
      }
    }
  }
  return rows;
}

function chunk(type, data) {
  const body = Buffer.concat([Buffer.from(type, "ascii"), data]);
  const length = Buffer.alloc(4);
  length.writeUInt32BE(data.length);
  const checksum = Buffer.alloc(4);
  checksum.writeUInt32BE(crc32(body));
  return Buffer.concat([length, body, checksum]);
}

function png(size) {
  const header = Buffer.alloc(13);
  header.writeUInt32BE(size, 0);
  header.writeUInt32BE(size, 4);
  header[8] = 8; // bits per channel
  header[9] = 2; // colour type: RGB, no alpha
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk("IHDR", header),
    chunk("IDAT", deflateSync(pixels(size), { level: 9 })),
    chunk("IEND", Buffer.alloc(0)),
  ]);
}

for (const [name, size] of ICONS) {
  writeFileSync(new URL(`../public/${name}`, import.meta.url), png(size));
  console.log(`${name}: ${size}x${size}`);
}
