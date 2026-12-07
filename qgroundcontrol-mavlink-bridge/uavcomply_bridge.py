#!/usr/bin/env python3
"""
UAVComply QGroundControl & PX4 MAVLink Auto-Sync Bridge (MIT License)

Watches a local QGroundControl / Mission Planner telemetry directory for
PX4 (.ulg), ArduPilot (.bin), DJI FlightRecord (.txt), and MAVLink (.tlog) files
and uploads new files cleanly using SHA-256 deduplication.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, Optional, Set

SUPPORTED_EXTENSIONS = {".ulg", ".bin", ".txt", ".tlog", ".csv"}
DEFAULT_STATE_FILE = Path.home() / ".uavcomply" / "bridge_uploaded_hashes.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def load_seen_hashes(state_path: Path) -> Set[str]:
    if not state_path.exists():
        return set()
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return {str(x) for x in data}
    except Exception:
        pass
    return set()


def save_seen_hashes(state_path: Path, seen: Set[str]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(sorted(seen), indent=2), encoding="utf-8")


def build_multipart_body(
    fields: Dict[str, str],
    file_field: str,
    filename: str,
    file_bytes: bytes,
) -> tuple[bytes, str]:
    boundary = f"----uavcomplyboundary{int(time.time() * 1000)}"
    chunks: list[bytes] = []
    for k, v in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(
            f'Content-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode(
                "utf-8"
            )
        )
    chunks.append(f"--{boundary}\r\n".encode("utf-8"))
    chunks.append(
        (
            f'Content-Disposition: form-data; name="{file_field}"; '
            f'filename="{filename}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8")
    )
    chunks.append(file_bytes)
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def check_dispatch_gate(
    base_url: str, api_key: str, aircraft_id: str, corridor_id: Optional[str] = None
) -> dict:
    url = f"{base_url.rstrip('/')}/api/v1/dispatch/check"
    payload = {"aircraftId": aircraft_id, "lockedHttpCode": True}
    if corridor_id:
        payload["corridorId"] = corridor_id
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Dispatch gate HTTP {exc.code}: {body}") from exc


def upload_log_file(
    path: Path,
    base_url: str,
    api_key: str,
    aircraft_id: Optional[str] = None,
    source: str = "qgroundcontrol_bridge",
) -> dict:
    digest = sha256_file(path)
    raw = path.read_bytes()
    ext = path.suffix.lower()
    if ext == ".ulg":
        url = f"{base_url.rstrip('/')}/api/v1/integrations/qgc/upload"
    else:
        url = f"{base_url.rstrip('/')}/api/v1/telemetry/ingest"

    fields: Dict[str, str] = {"source": source, "sha256": digest}
    if aircraft_id:
        fields["aircraftId"] = aircraft_id

    body, content_type = build_multipart_body(fields, "file", path.name, raw)
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": content_type,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def scan_once(
    watch_dir: Path,
    base_url: str,
    api_key: str,
    state_file: Path,
    aircraft_id: Optional[str] = None,
) -> int:
    seen = load_seen_hashes(state_file)
    uploaded = 0
    for path in sorted(watch_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        digest = sha256_file(path)
        if digest in seen:
            continue
        result = upload_log_file(path, base_url, api_key, aircraft_id=aircraft_id)
        seen.add(digest)
        save_seen_hashes(state_file, seen)
        uploaded += 1
        print(json.dumps({"file": str(path), "sha256": digest, "result": result}))
    return uploaded


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="UAVComply QGroundControl & MAVLink Bridge")
    parser.add_argument("--watch", type=Path, help="Telemetry folder to watch")
    parser.add_argument("--once", action="store_true", help="Upload unseen files and exit")
    parser.add_argument("--poll-seconds", type=int, default=10, help="Polling interval in seconds")
    parser.add_argument("--base-url", default=os.environ.get("UAVCOMPLY_BASE_URL", "https://www.uavcomply.com"))
    parser.add_argument("--api-key", default=os.environ.get("UAVCOMPLY_API_KEY", ""))
    parser.add_argument("--aircraft-id", default=os.environ.get("UAVCOMPLY_AIRCRAFT_ID", ""))
    parser.add_argument("--dispatch-check", action="store_true", help="Check pre-arm dispatch gate and exit")
    parser.add_argument("--corridor-id", default=None)
    parser.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE)

    args = parser.parse_args(argv)
    if not args.api_key:
        print("Error: Set UAVCOMPLY_API_KEY or pass --api-key.", file=sys.stderr)
        return 2

    if args.dispatch_check:
        if not args.aircraft_id:
            print("Error: --aircraft-id is required for --dispatch-check.", file=sys.stderr)
            return 2
        res = check_dispatch_gate(args.base_url, args.api_key, args.aircraft_id, args.corridor_id)
        print(json.dumps(res, indent=2))
        return 0 if res.get("decision") != "NO_GO" else 1

    if not args.watch or not args.watch.exists():
        print("Error: Pass an existing directory with --watch.", file=sys.stderr)
        return 2

    if args.once:
        scan_once(args.watch, args.base_url, args.api_key, args.state_file, args.aircraft_id or None)
        return 0

    print(f"Watching {args.watch} -> {args.base_url} (interval {args.poll_seconds}s)")
    while True:
        try:
            scan_once(args.watch, args.base_url, args.api_key, args.state_file, args.aircraft_id or None)
        except Exception as exc:
            print(f"Sync warning: {exc}", file=sys.stderr)
        time.sleep(max(2, args.poll_seconds))


if __name__ == "__main__":
    raise SystemExit(main())
