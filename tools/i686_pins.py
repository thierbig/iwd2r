"""Judge an i686 compile log against the known 32-bit layout-pin failures.

Usage: python3 -I tools/i686_pins.py BUILD_LOG [--known FILE] [--repo DIR]

The i686 compile (tools/i686_compile.sh) runs `ninja -k 0`, so every
translation unit reports every failing static_assert. A 32-bit layout pin is
a `static_assert(sizeof(void*) != 4 || ...)` line in src/*.h. The known
failures (tools/i686_known_failures.txt: `<header>\\t<the pin's source line,
whitespace-collapsed>`, `#` comments) are pins whose fix lies in a lane this
change may not edit; each one names its cause there. Exit 1 when the log has
any compile error that is not a failing pin, or a failing pin that is not
listed; exit 0 otherwise. Listed pins that now hold are reported as stale
(delete them from the list), without failing.
"""

import argparse
import glob
import os
import re
import sys

PIN = "sizeof(void*) != 4"
ASSERT_RE = re.compile(r"(src/[\w/]+\.h):(\d+):\d+: error: static assertion failed")


def norm(line):
    return " ".join(line.split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--known", default=None)
    ap.add_argument("--repo", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    known_path = args.known or os.path.join(repo, "tools", "i686_known_failures.txt")

    total = 0
    for h in glob.glob(os.path.join(repo, "src", "**", "*.h"), recursive=True):
        with open(h, encoding="utf-8", errors="replace") as f:
            total += sum(1 for line in f if "static_assert(" + PIN in line)

    known = set()
    if os.path.exists(known_path):
        with open(known_path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                path, _, text = line.partition("\t")
                known.add((path, norm(text)))

    failing = set()
    other = []
    cache = {}
    with open(args.log, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = ASSERT_RE.search(line)
            if m:
                path, num = m.group(1), int(m.group(2))
                if path not in cache:
                    with open(os.path.join(repo, path), encoding="utf-8", errors="replace") as h:
                        cache[path] = h.read().split("\n")
                src = cache[path][num - 1]
                if PIN in src:
                    failing.add((path, norm(src)))
                    continue
                other.append(line.strip())
            elif "error:" in line:
                other.append(line.strip())

    unexpected = sorted(failing - known)
    stale = sorted(known - failing)
    print(f"i686 pins: {total} in src/*.h, {total - len(failing)} hold, {len(failing)} fail "
          f"({len(failing & known)} known, {len(unexpected)} unexpected)")
    for path, text in unexpected:
        print(f"  UNEXPECTED {path}: {text}")
    if stale:
        print(f"  {len(stale)} known failure(s) now hold; delete them from {os.path.relpath(known_path, repo)}:")
        for path, text in stale[:5]:
            print(f"    {path}: {text}")
        if len(stale) > 5:
            print(f"    ... {len(stale) - 5} more")
    seen = set()
    other_unique = [e for e in other if not (e in seen or seen.add(e))]
    for e in other_unique[:20]:
        print(f"  ERROR {e}")
    if len(other_unique) > 20:
        print(f"  ... {len(other_unique) - 20} more errors")
    return 1 if unexpected or other_unique else 0


if __name__ == "__main__":
    sys.exit(main())
