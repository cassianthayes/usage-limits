#!/usr/bin/env python3
"""Read OpenCode Go usage and print a compact JSON snapshot for the plasmoid."""

from __future__ import annotations

import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

USAGE_URL = "https://opencode.ai/zen/go/v1/usage"
WINDOWS = (
    ("rolling", "5-hour", "%H:%M"),
    ("weekly", "Weekly", "%d.%m"),
    ("monthly", "Monthly", "%d.%m"),
)


def config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME")
    config_home = Path(base).expanduser() if base else Path.home() / ".config"
    return config_home / "opencode-go-usage" / "config.json"


def emit(label: str, error: str = "", tooltip: str = "") -> None:
    print(json.dumps({"label": label, "error": error, "tooltip": tooltip}))


def load_saved_config() -> dict:
    path = config_path()
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        key = raw.strip()
        return {"api_key": key} if key else {}
    return data if isinstance(data, dict) else {}


def save_config(config: dict) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)


def credentials() -> tuple[str, str]:
    saved = load_saved_config()
    key = (
        os.environ.get("OPENCODE_GO_API_KEY")
        or os.environ.get("OPENCODE_API_KEY")
        or saved.get("api_key")
        or ""
    ).strip()
    org = (
        os.environ.get("OPENCODE_GO_ORG_ID")
        or os.environ.get("OPENCODE_ORG_ID")
        or saved.get("org_id")
        or ""
    ).strip()
    if key.lower().startswith("bearer "):
        key = key[7:].strip()
    return key, org


def request_usage(key: str, org: str) -> tuple[dict | None, str]:
    headers = {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": "opencode-go-kde-widget/1.0",
    }
    if org:
        headers["x-opencode-org-id"] = org
    request = urllib.request.Request(USAGE_URL, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response), ""
    except urllib.error.HTTPError as error:
        if error.code == 401:
            return None, "OpenCode Go rejected the API key (HTTP 401)"
        if error.code == 403:
            return None, "OpenCode Go denied access (HTTP 403); try setting the org id"
        if error.code == 429:
            return None, "OpenCode Go usage request was rate-limited (HTTP 429)"
        return None, f"OpenCode Go usage request failed (HTTP {error.code})"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        return None, f"OpenCode Go usage request failed ({error})"


def format_reset(value, date_format: str) -> str:
    if isinstance(value, str) and value:
        try:
            text = value[:-1] + "+00:00" if value.endswith("Z") else value
            moment = datetime.fromisoformat(text)
        except ValueError:
            return ""
        return moment.astimezone().strftime(date_format)
    if isinstance(value, (int, float)):
        seconds = value / 1000 if value > 100_000_000_000 else value
        try:
            return datetime.fromtimestamp(seconds).strftime(date_format)
        except (OverflowError, OSError, ValueError):
            return ""
    return ""


def parse_meter(value, date_format: str) -> dict | None:
    if not isinstance(value, dict):
        return None
    percent = value.get("percent")
    if not isinstance(percent, (int, float)):
        return None
    return {
        "used": max(0, min(100, round(percent))),
        "reset": format_reset(value.get("resetsAt"), date_format),
        "limited": value.get("status") == "rate-limited",
    }


def snapshot(payload: dict) -> tuple[str, str] | None:
    usage = payload.get("usage") if isinstance(payload, dict) else None
    if not isinstance(usage, dict):
        return None

    label_parts: list[str] = []
    detail_parts: list[str] = []
    for key, name, date_format in WINDOWS:
        meter = parse_meter(usage.get(key), date_format)
        if meter is None:
            label_parts.append("—")
            continue
        value = "LIMIT" if meter["limited"] else f"{meter['used']}%"
        label_parts.append(value)
        line = f"{name}: {value}"
        if meter["reset"]:
            line += f" (resets {meter['reset']})"
        detail_parts.append(line)
    return ", ".join(label_parts), "\n".join(detail_parts)


def set_key() -> int:
    key = getpass.getpass("OpenCode Go API key (input hidden): ").strip()
    if not key:
        print("No key entered; nothing changed.", file=sys.stderr)
        return 1
    if key.lower().startswith("bearer "):
        key = key[7:].strip()

    config = load_saved_config()
    config["api_key"] = key
    save_config(config)
    print(f"Saved key to {config_path()}")

    _, org = credentials()
    payload, error = request_usage(key, org)
    if error:
        print(f"Saved, but verification failed: {error}", file=sys.stderr)
        return 1
    result = snapshot(payload)
    if result is None:
        print("Saved, but the response contained no usage data.", file=sys.stderr)
        return 1
    print(f"Verified: {result[0]}")
    return 0


def set_org() -> int:
    org = input("OpenCode org id (leave blank to clear): ").strip()
    config = load_saved_config()
    if org:
        config["org_id"] = org
    else:
        config.pop("org_id", None)
    save_config(config)
    if org:
        print(f"Saved org id {org} to {config_path()}")
    else:
        print(f"Cleared org id in {config_path()}")
    return 0


def main(argv: list[str]) -> int:
    if "--set-key" in argv:
        return set_key()
    if "--set-org" in argv:
        return set_org()

    key, org = credentials()
    if not key:
        emit(
            "Usage unavailable",
            "No OpenCode Go API key. Run: python3 usage.py --set-key",
        )
        return 0

    payload, error = request_usage(key, org)
    if error:
        emit("Usage unavailable", error)
        return 0

    result = snapshot(payload)
    if result is None:
        emit(
            "Usage unavailable",
            "OpenCode Go returned no usage data",
        )
        return 0

    label, tooltip = result
    emit(label, "", tooltip)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
