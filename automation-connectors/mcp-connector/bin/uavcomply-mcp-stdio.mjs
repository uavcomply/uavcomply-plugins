#!/usr/bin/env node
/**
 * UAVComply Stdio MCP Connector (MIT License)
 * Reads newline-delimited JSON-RPC 2.0 messages on stdin and forwards to POST /api/mcp.
 */

import readline from "node:readline";

const BASE_URL = (process.env.UAVCOMPLY_BASE_URL || "https://www.uavcomply.com").replace(/\/+$/, "");
const API_KEY = (process.env.UAVCOMPLY_API_KEY || "").trim();

const rl = readline.createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

function writeResponse(payload) {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
}

rl.on("line", async (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;

  let rpc;
  try {
    rpc = JSON.parse(trimmed);
  } catch {
    writeResponse({
      jsonrpc: "2.0",
      id: null,
      error: { code: -32700, message: "Parse error: invalid JSON." },
    });
    return;
  }

  try {
    const headers = { "Content-Type": "application/json" };
    if (API_KEY) {
      headers.Authorization = `Bearer ${API_KEY}`;
    }
    const res = await fetch(`${BASE_URL}/api/mcp`, {
      method: "POST",
      headers,
      body: JSON.stringify(rpc),
    });
    const json = await res.json();
    writeResponse(json);
  } catch (err) {
    writeResponse({
      jsonrpc: "2.0",
      id: rpc?.id ?? null,
      error: {
        code: -32000,
        message: err instanceof Error ? err.message : "MCP transport failed.",
      },
    });
  }
});
