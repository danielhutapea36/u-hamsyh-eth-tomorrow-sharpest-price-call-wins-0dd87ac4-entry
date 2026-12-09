#!/usr/bin/env python3
"""ETH Tomorrow: Sharpest Price Call Wins -- make.fun entry program.

Writes one sharp ETH price call for tomorrow (10 Dec 2026) to
``/output/entry.txt``: direction DOWN, catalyst the hot US CPI print
on 10 Dec, exact invalidation at the 24h high.

Market snapshot (CoinGecko public API, fetched 9 Dec 2026 ~07:35 WIB,
last_updated_at 1796776506):
  ETH now $1,431.86, 24h change -0.40%, 24h range $1,409.11-$1,457.50,
  7d range $1,328.51-$1,645.41, 7d change -13.0%.

Derivation (Decimal, exact, no floats):
  gap    = now - low24          = 1431.86 - 1409.11 = 22.75
  target = low24 - gap * 0.48   = 1409.11 - 10.92   = 1398.19
  The call extends roughly half the now-to-24h-low gap below that low,
  the way a hot CPI print extends a slide already running: ETH fell
  from $1,645.41 on 3 Dec to $1,328.51 on 6 Dec before bouncing, and is
  still -13% on the week. Bounds enforced: target below the 24h low
  and above the 7d low; invalidation is the 24h high, so a trade above
  it genuinely proves the down call wrong.

Gate (RULES.txt): UTF-8 text of 1 to 240 characters, not only
whitespace, one or two sentences. The line states a direction, one
specific checkable catalyst, and one exact invalidation price.
"""

from __future__ import annotations

import os
import re
import sys
from decimal import Decimal

# --- Market snapshot: CoinGecko, 9 Dec 2026 ~07:35 WIB -------------------
NOW = Decimal("1431.86")        # ETH/USD at fetch time
LOW_24H = Decimal("1409.11")    # 24h low
HIGH_24H = Decimal("1457.50")   # 24h high (invalidation level)
LOW_7D = Decimal("1328.51")     # 7d low (floor for the target)
WEEKLY_SLIDE_PCT = 13           # rounded 7d change, -13.0%
EXTENSION = Decimal("0.48")     # share of the now-to-low gap extended below the low

MIN_CHARS = 1
MAX_CHARS = 240


def derive_target() -> Decimal:
    """Target price: extend ~half the now-to-24h-low gap below that low."""
    gap = NOW - LOW_24H
    target = LOW_24H - gap * EXTENSION
    target = target.quantize(Decimal("0.01"))
    assert LOW_7D < target < LOW_24H, f"target {target} outside bounds"
    assert HIGH_24H > NOW, "invalidation must sit above the current price"
    return target


def money(value: Decimal) -> str:
    """$1,398.19 style formatting."""
    return f"${value:,.2f}"


def build_line() -> str:
    """The single sharp call: direction, catalyst, invalidation."""
    target = derive_target()
    return (
        f"ETH falls to {money(target)} tomorrow as a hot US CPI print on "
        f"10 Dec extends the -{WEEKLY_SLIDE_PCT}% weekly slide below the "
        f"{money(LOW_24H)} 24h low; wrong if ETH trades above "
        f"{money(HIGH_24H)}."
    )


def sentence_count(text: str) -> int:
    """Count sentences, ignoring decimal points inside prices.

    A sentence ends at . ! or ? when followed by whitespace plus a
    capital letter, or at the very end of the text.
    """
    stripped = text.strip()
    ends = re.findall(r"[.!?](?=\s+[A-Z]|$)", stripped)
    return max(1, len(ends))


def validate(text: str) -> list[str]:
    """Return a list of gate failures; empty means the line passes."""
    failures: list[str] = []
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        failures.append(f"length {len(text)} outside {MIN_CHARS}-{MAX_CHARS}")
    if not text.strip():
        failures.append("only whitespace")
    if text != text.strip():
        failures.append("leading or trailing whitespace")
    if any(ord(ch) < 32 and ch not in "\t" for ch in text):
        failures.append("control character present")
    if "\n" in text or "\r" in text:
        failures.append("more than one line")
    if sentence_count(text) > 2:
        failures.append(f"{sentence_count(text)} sentences, max 2")
    if not re.search(r"\$\d[\d,]*\.\d{2}", text):
        failures.append("no exact price in the call")
    if "wrong if" not in text.lower():
        failures.append("no invalidation clause")
    if not any(word in text for word in ("falls", "rises", "climbs", "drops")):
        failures.append("no direction word")
    return failures


def write_entry(text: str) -> str:
    """Write the line to /output/entry.txt and byte-verify the round trip."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.txt")
    os.makedirs(out_dir, exist_ok=True)
    data = text.encode("utf-8")
    with open(path, "wb") as handle:
        handle.write(data)
    with open(path, "rb") as handle:
        read_back = handle.read()
    assert read_back == data, "read-back bytes differ from written bytes"
    assert read_back.decode("utf-8") == text, "read-back text differs"
    return path


def self_test() -> tuple[int, int]:
    """Run the gate against known cases; return (passed, total)."""
    line = build_line()
    cases = [
        (line, True, "the call itself"),
        ("", False, "empty"),
        ("   ", False, "whitespace only"),
        ("x" * 241, False, "241 chars"),
        ("x" * 240, False, "240 chars but no price/direction"),
        ("ETH falls to $1,398.19 tomorrow; wrong above $1,457.50.\x01", False, "control char"),
        ("ETH falls to $1,398.19 tomorrow.\nWrong above $1,457.50.", False, "two lines"),
        (" ETH falls to $1,398.19 tomorrow; wrong above $1,457.50.", False, "leading space"),
        ("ETH falls to $1,398.19 tomorrow; wrong above $1,457.50. ", False, "trailing space"),
        ("ETH falls tomorrow; wrong above $1,457.50.", False, "no exact target price"),
        ("ETH falls to $1,398.19 tomorrow as CPI prints hot.", False, "no invalidation clause"),
        ("ETH moves to $1,398.19 tomorrow; wrong above $1,457.50.", False, "no direction word"),
        ("ETH falls to $1,398.19 tomorrow. CPI prints hot. Wrong above $1,457.50.", False, "three sentences"),
        ("ETH falls to $1,398.19 tomorrow as a hot CPI print lands; wrong if ETH trades above $1,457.50.", True, "two-sentence variant"),
    ]
    passed = 0
    for text, expected, label in cases:
        ok = not validate(text)
        status = "PASS" if ok == expected else "FAIL"
        if ok == expected:
            passed += 1
        print(f"  [{status}] {label}: expected={'pass' if expected else 'fail'}, got={'pass' if ok else 'fail'}")
    return passed, len(cases)


def main() -> int:
    line = build_line()
    failures = validate(line)
    if failures:
        print("GATE FAILED:", "; ".join(failures), file=sys.stderr)
        return 1
    passed, total = self_test()
    print(f"self-test: {passed}/{total}")
    if passed != total:
        print("SELF-TEST FAILED", file=sys.stderr)
        return 1
    path = write_entry(line)
    print(f"wrote {path}: {len(line)} chars, {len(line.encode('utf-8'))} bytes")
    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
