// news-image-20261206 — "The World in One Day", Sunday 6 December 2026.
//
// What this program does: it hands the grader the entry image. The image
// itself was composed at build time (see compose.py) and shipped in this
// repository as entry.png, so this file never draws, encodes or changes a
// pixel — it only validates the shipped file and copies it, byte for byte,
// into the output directory. That keeps the graded run deterministic:
// no network, no clock, no locale, no randomness.
//
// Run it like this:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
//
// Node 22, standard library only. The output directory comes from the
// MAKEFUN_OUTPUT_DIR environment variable and defaults to /output.

import * as fs from 'node:fs';
import { join as joinPath } from 'node:path';

const ENTRY_FILE = new URL('./entry.png', import.meta.url);
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const OUTPUT_FILE = joinPath(OUTPUT_DIR, 'entry.png');

const BYTE_LIMIT = 1_048_576;
const SIDE_LIMIT = 1024;
const PNG_MAGIC = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

function validationError(image: Buffer): string | null {
  if (image.length < 24) {
    return 'entry.png is too short to be a PNG';
  }
  for (let i = 0; i < PNG_MAGIC.length; i++) {
    if (image[i] !== PNG_MAGIC[i]) {
      return 'entry.png is not a PNG';
    }
  }
  if (image.toString('ascii', 12, 16) !== 'IHDR') {
    return 'entry.png has no IHDR chunk';
  }
  const width = image.readUInt32BE(16);
  const height = image.readUInt32BE(20);
  if (width > SIDE_LIMIT || height > SIDE_LIMIT) {
    return `entry.png is ${width}x${height} (max ${SIDE_LIMIT}x${SIDE_LIMIT})`;
  }
  if (image.length > BYTE_LIMIT) {
    return `entry.png is ${image.length} bytes (max ${BYTE_LIMIT})`;
  }
  return null;
}

function main(): void {
  const image = fs.readFileSync(ENTRY_FILE);
  const problem = validationError(image);
  if (problem !== null) {
    console.error(`gate: ${problem}`);
    process.exit(1);
  }
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.copyFileSync(ENTRY_FILE, OUTPUT_FILE);
  console.log(`copied entry.png to ${OUTPUT_FILE} (${image.length} bytes)`);
}

main();
