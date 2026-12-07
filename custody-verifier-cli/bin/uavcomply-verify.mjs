#!/usr/bin/env node
/**
 * UAVComply Standalone SHA-256 Custody Verifier CLI (MIT License)
 * Zero external dependencies. Runs on Node.js 20+.
 */

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import path from "node:path";

const DEFAULT_BASE_URL = "https://www.uavcomply.com";
const PX4_ULG_MAGIC = Buffer.from([0x55, 0x4c, 0x6f, 0x67, 0x01, 0x12, 0x35]);

function detectTelemetryMagic(buffer, filename) {
  if (buffer.length >= 7 && buffer.subarray(0, 7).equals(PX4_ULG_MAGIC)) {
    return "PX4_ULOG";
  }
  if (buffer.length >= 4 && buffer[0] === 0xa3 && buffer[1] === 0x95 && buffer[2] === 0x80) {
    return "ARDUPILOT_DATAFLASH_BIN";
  }
  const lower = filename.toLowerCase();
  if (lower.endsWith(".txt")) return "DJI_FLIGHTRECORD_TXT";
  if (lower.endsWith(".tlog")) return "MAVLINK_TLOG";
  if (lower.endsWith(".csv")) return "CSV_TELEMETRY";
  return "BINARY_TELEMETRY";
}

function sha256Buffer(buffer) {
  return createHash("sha256").update(buffer).digest("hex");
}

function parseFlags(args) {
  const flags = {
    baseUrl: process.env.UAVCOMPLY_BASE_URL || DEFAULT_BASE_URL,
    file: "",
    json: false,
  };
  const positional = [];
  for (let i = 0; i < args.length; i += 1) {
    const arg = args[i];
    if (arg === "--base-url" && args[i + 1]) {
      flags.baseUrl = args[++i];
    } else if (arg === "--file" && args[i + 1]) {
      flags.file = args[++i];
    } else if (arg === "--json") {
      flags.json = true;
    } else {
      positional.push(arg);
    }
  }
  return { flags, positional };
}

function printHelp() {
  console.log(`UAVComply Custody Verifier CLI (MIT)

Usage:
  uavcomply-verify file <path-to-log> [--json]
  uavcomply-verify id <verification-id> [--file <local-log>] [--base-url <url>] [--json]
`);
}

async function main() {
  const { flags, positional } = parseFlags(process.argv.slice(2));
  const [command, target] = positional;

  if (!command || command === "--help" || command === "-h") {
    printHelp();
    process.exit(command ? 0 : 1);
  }

  if (command === "file") {
    if (!target) {
      console.error("Missing file path.");
      process.exit(2);
    }
    const resolved = path.resolve(target);
    const raw = readFileSync(resolved);
    const sha256 = sha256Buffer(raw);
    const format = detectTelemetryMagic(raw, resolved);
    const out = { ok: true, file: resolved, bytes: raw.length, format, sha256 };
    console.log(flags.json ? JSON.stringify(out, null, 2) : `SHA-256 (${format}): ${sha256}`);
    process.exit(0);
  }

  if (command === "id") {
    if (!target) {
      console.error("Missing verification ID.");
      process.exit(2);
    }
    const url = `${flags.baseUrl.replace(/\/+$/, "")}/api/verify/${encodeURIComponent(target)}`;
    const res = await fetch(url);
    if (!res.ok) {
      console.error(`Verification lookup failed (${res.status}) for ${target}`);
      process.exit(1);
    }
    const payload = await res.json();
    const record = payload?.record;
    if (!record) {
      console.error("No verification record returned.");
      process.exit(1);
    }

    let localDigestMatch = null;
    if (flags.file) {
      const localBytes = readFileSync(path.resolve(flags.file));
      const localSha = sha256Buffer(localBytes);
      localDigestMatch = localSha.toLowerCase() === String(record.sha256Hash || "").toLowerCase();
    }

    const out = {
      ok: localDigestMatch !== false,
      id: record.id,
      aircraftLabel: record.aircraftLabel,
      airworthinessStatus: record.airworthinessStatus,
      sha256Hash: record.sha256Hash,
      localDigestMatch,
    };
    console.log(flags.json ? JSON.stringify(out, null, 2) : JSON.stringify(out));
    process.exit(out.ok ? 0 : 3);
  }

  printHelp();
  process.exit(2);
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : String(err));
  process.exit(1);
});
