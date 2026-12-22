#!/usr/bin/env python3
"""Publish a small, protocol-validated V2Ray subscription from one upstream."""
# Generated output is committed by the dedicated refresh workflow.
import json
import urllib.request
from pathlib import Path

SOURCE = "https://raw.githubusercontent.com/mrdevmohamed/v2ray-configs/main/server-metrics.json"
OUTPUT = Path("quality-sub.txt")
MAX_LATENCY_MS = 500.0
MAX_CONFIGS = 100
SUPPORTED = ("vless://", "vmess://", "trojan://", "ss://", "hysteria2://", "hy2://")


def main() -> None:
    request = urllib.request.Request(
        SOURCE,
        headers={"User-Agent": "V2ray-Sadi-Quality-Feed/1.0"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.load(response)

    candidates = []
    seen = set()
    for item in payload:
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
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        candidates.append((float(latency), normalized))

    candidates.sort(key=lambda entry: entry[0])
    selected = [config for _, config in candidates[:MAX_CONFIGS]]
    if len(selected) < 20:
        raise SystemExit(
            f"Refusing to publish only {len(selected)} configs; "
            "at least 20 protocol-validated configs are required."
        )

    OUTPUT.write_text("\n".join(selected) + "\n", encoding="utf-8")
    print(
        f"Published {len(selected)} unique configs "
        f"(protocol-validated, <= {MAX_LATENCY_MS:.0f} ms) to {OUTPUT}."
    )


if __name__ == "__main__":
    main()
