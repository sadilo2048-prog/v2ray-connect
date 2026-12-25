#!/usr/bin/env python3
"""Publish a rotating, protocol-validated V2Ray subscription from one upstream."""
import hashlib
import json
import time
import urllib.request
from pathlib import Path

SOURCE = "https://raw.githubusercontent.com/mrdevmohamed/v2ray-configs/main/server-metrics.json"
OUTPUT = Path("quality-sub.txt")
HISTORY = Path("quality-history.json")
MAX_LATENCY_MS = 500.0
MAX_CONFIGS = 100
MIN_CONFIGS = 20
HISTORY_HOURS = 24
SUPPORTED = ("vless://", "vmess://", "trojan://", "ss://", "hysteria2://", "hy2://")


def fingerprint(config: str) -> str:
    return hashlib.sha256(config.encode("utf-8")).hexdigest()


def load_history(now: float) -> dict[str, float]:
    if not HISTORY.exists():
        return {}
    try:
        raw = json.loads(HISTORY.read_text(encoding="utf-8"))
        entries = raw.get("published", {})
        if not isinstance(entries, dict):
            raise ValueError("history 'published' field is not an object")
        cutoff = now - HISTORY_HOURS * 60 * 60
        return {
            str(key): float(timestamp)
            for key, timestamp in entries.items()
            if isinstance(key, str)
            and isinstance(timestamp, (int, float))
            and cutoff <= float(timestamp) <= now
        }
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        raise SystemExit(f"Refusing to rotate configs with unreadable history: {error}")


def main() -> None:
    now = time.time()
    request = urllib.request.Request(
        SOURCE,
        headers={"User-Agent": "V2ray-Sadi-Quality-Feed/1.1"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.load(response)
    if not isinstance(payload, list):
        raise SystemExit("Upstream response is not a JSON list; keeping previous feed.")

    history = load_history(now)
    candidates = []
    seen = set()
    recent_skipped = 0
    for item in payload:
        if not isinstance(item, dict):
            continue
        config = item.get("config")
        latency = item.get("latency_ms")
        method = str(item.get("test_method") or "")
        if not isinstance(config, str) or not config.startswith(SUPPORTED):
            continue
        if not isinstance(latency, (int, float)) or latency <= 0 or latency > MAX_LATENCY_MS:
            continue
        if not method.startswith("protocol-"):
            continue
        normalized = config.strip()
        if not normalized:
            continue
        digest = fingerprint(normalized)
        if digest in seen:
            continue
        seen.add(digest)
        if digest in history:
            recent_skipped += 1
            continue
        candidates.append((float(latency), normalized, digest))

    candidates.sort(key=lambda entry: entry[0])
    selected = candidates[:MAX_CONFIGS]
    if len(selected) < MIN_CONFIGS:
        raise SystemExit(
            f"Refusing to publish only {len(selected)} fresh configs "
            f"after a {HISTORY_HOURS}-hour cooldown; previous feed and history are preserved."
        )

    # Record only configs actually published. The workflow commits both files together.
    output_text = "\n".join(config for _, config, _ in selected) + "\n"
    new_history = dict(history)
    for _, _, digest in selected:
        new_history[digest] = now

    OUTPUT.write_text(output_text, encoding="utf-8")
    HISTORY.write_text(
        json.dumps(
            {"version": 1, "cooldown_hours": HISTORY_HOURS, "published": new_history},
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    print(
        f"Published {len(selected)} fresh unique configs "
        f"(protocol-validated, <= {MAX_LATENCY_MS:.0f} ms); "
        f"skipped {recent_skipped} recently published configs. "
        f"Global feed cooldown: {HISTORY_HOURS} hours."
    )


if __name__ == "__main__":
    main()
