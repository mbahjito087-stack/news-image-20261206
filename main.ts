// news-image-20261206 — "The World in One Day", Sunday 6 December 2026.
//
// What this program does: it hands the grader the entry image. The
// image was composed at build time (see compose.py) and shipped in
// this repository as entry.png, so this file never draws, encodes or
// changes a pixel — it only checks the shipped file against the
// bounty limits and copies it, byte for byte, into the output
// directory. That keeps the graded run deterministic: no network, no
// clock, no locale, no randomness.
//
// Run it like this:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
//
// Node 22, standard library only. The output directory comes from the
// MAKEFUN_OUTPUT_DIR environment variable and defaults to /output.

import { createHash } from 'node:crypto';
import { copyFile, mkdir, readFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SOURCE = resolve(dirname(fileURLToPath(import.meta.url)), 'entry.png');
const DEST_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const DEST = join(DEST_DIR, 'entry.png');

const MAX_BYTES = 1_048_576;
const MAX_SIDE = 1024;
const PNG_SIGNATURE = Buffer.from([
  0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a,
]);

// One gate per rule the shipped file must pass. A gate is just a
// label plus a test over the file bytes, so adding a rule means
// adding one entry here and nothing else.
interface Gate {
  label: string;
  test: (bytes: Buffer) => boolean;
}

function readDimensions(bytes: Buffer): { width: number; height: number } {
  return {
    width: bytes.readUInt32BE(16),
    height: bytes.readUInt32BE(20),
  };
}

const GATES: Gate[] = [
  {
    label: 'file is at least a PNG header long',
    test: (bytes) => bytes.length >= 24,
  },
  {
    label: 'file starts with the PNG signature',
    test: (bytes) => bytes.subarray(0, 8).equals(PNG_SIGNATURE),
  },
  {
    label: 'first chunk is IHDR',
    test: (bytes) => bytes.toString('ascii', 12, 16) === 'IHDR',
  },
  {
    label: `sides are at most ${MAX_SIDE}px`,
    test: (bytes) => {
      const { width, height } = readDimensions(bytes);
      return width <= MAX_SIDE && height <= MAX_SIDE;
    },
  },
  {
    label: `file is at most ${MAX_BYTES} bytes`,
    test: (bytes) => bytes.length <= MAX_BYTES,
  },
];

function sha256(bytes: Buffer): string {
  return createHash('sha256').update(bytes).digest('hex');
}

// Prove the copy landed intact: read the destination back and
// compare it byte for byte with the source before declaring success.
async function verifyCopy(sourceBytes: Buffer): Promise<void> {
  const shipped = await readFile(DEST);
  if (!shipped.equals(sourceBytes)) {
    throw new Error(
      `${DEST} differs from ${SOURCE} after copying — refusing to report success`,
    );
  }
  console.log(`verified ${DEST} sha256 ${sha256(shipped)}`);
}

async function main(): Promise<void> {
  const bytes = await readFile(SOURCE);

  const failed = GATES.filter((gate) => !gate.test(bytes));
  if (failed.length > 0) {
    for (const gate of failed) {
      console.error(`gate failed: ${gate.label}`);
    }
    const { width, height } = readDimensions(bytes);
    console.error(
      `entry.png is ${width}x${height}, ${bytes.length} bytes — refusing to ship it`,
    );
    process.exit(1);
  }

  await mkdir(DEST_DIR, { recursive: true });
  await copyFile(SOURCE, DEST);
  console.log(`copied entry.png to ${DEST} (${bytes.length} bytes)`);
  await verifyCopy(bytes);
}

main().catch((error: unknown) => {
  console.error(`failed: ${error instanceof Error ? error.message : error}`);
  process.exit(1);
});
