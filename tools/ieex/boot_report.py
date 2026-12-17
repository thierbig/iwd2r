#!/usr/bin/env python3
"""Join an iwd2r_ieex_boot run with the static inventory.

    python3 -I tools/ieex/boot_report.py BOOT.jsonl [--out FILE]

BOOT.jsonl is iwd2r_ieex_boot --out's failure list. Every exe-image write run
the boot made ("patch" entries: a hook's jump, a patched instruction, a
table entry) is looked up in docs/ieex/addresses.tsv (tools/ieex/inventory.py)
for its exe function, our port status, Bart's lane and the seam kind; the
other entries (natives, calls, globals the host lacks) are listed as they
are. Writes docs/ieex/boot-measured.tsv by default and prints the counts the
report quotes.
"""
import bisect
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def scrub(text):
    """One line, at most 300 characters, the home directory as ~ (the run's
    paths are the user's)."""
    return text.replace(HOME, '~').replace('\t', ' ').replace('\n', ' ')[:300]


HOME = os.path.expanduser('~')


def main():
    args = sys.argv[1:]
    out = os.path.join(ROOT, 'docs', 'ieex', 'boot-measured.tsv')
    if '--out' in args:
        i = args.index('--out')
        out = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    entries = [json.loads(line) for line in open(args[0]) if line.strip()]
    rows = [line.rstrip('\n').split('\t') for line in open(os.path.join(ROOT, 'docs', 'ieex', 'addresses.tsv'))]
    head, rows = rows[0], rows[1:]
    col = {h: i for i, h in enumerate(head)}
    inv = {int(r[0], 16): r for r in rows}
    addrs = sorted(inv)

    def near(a, n):
        """The inventory row whose address the run [a, a + n) starts at or
        covers (hook bodies patch a few bytes past the hooked address)."""
        if a in inv:
            return inv[a]
        i = bisect.bisect_right(addrs, a) - 1
        if i >= 0 and a - addrs[i] < 16:
            return inv[addrs[i]]
        i = bisect.bisect_left(addrs, a)
        if i < len(addrs) and addrs[i] < a + n:
            return inv[addrs[i]]
        return None

    kinds = collections.Counter(e['kind'] for e in entries)
    patch = [e for e in entries if e['kind'] == 'patch']
    by_ported = collections.Counter()
    by_lane = collections.Counter()
    by_sub = collections.Counter()
    by_seam = collections.Counter()
    unmatched = 0
    with open(out, 'w') as f:
        f.write('kind\tkey\tcount\tbytes\tinventory_kind\tsubsystem\tlane\texe_function\texe_name\tported\tseam\tsite\tdetail\n')
        for e in entries:
            if e['kind'] in ('helper-binding', 'print', 'messagebox'):
                continue
            r = None
            nbytes = ''
            if e['kind'] == 'patch':
                nbytes = e['detail'].split()[0]
                r = near(int(e['key'], 16), int(nbytes))
                if r is None:
                    unmatched += 1
                else:
                    by_ported[r[col['ported']]] += 1
                    by_lane[r[col['lane']] or '-'] += 1
                    by_sub[r[col['subsystem']] or '-'] += 1
                    by_seam[r[col['seam']].split(' (')[0]] += 1
            f.write('\t'.join([
                e['kind'], scrub(e['key']), str(e['count']), nbytes,
                r[col['kind']] if r else '', r[col['subsystem']] if r else '', r[col['lane']] if r else '',
                r[col['exe_function']] if r else '', r[col['exe_name']] if r else '',
                r[col['ported']] if r else '', r[col['seam']] if r else '',
                e.get('site', ''), scrub(e.get('detail', ''))]) + '\n')
    print('boot entries by kind:', dict(sorted(kinds.items())))
    print(f'exe-image write runs: {len(patch)} ({unmatched} not in the inventory)')
    print('  by port status of the hooked function:', dict(by_ported.most_common()))
    print('  in Bart\'s lane:', by_lane.get('bart', 0))
    print('  by seam:', dict(by_seam.most_common()))
    print('  by subsystem (top 15):', dict(by_sub.most_common(15)))
    print(f'wrote {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
