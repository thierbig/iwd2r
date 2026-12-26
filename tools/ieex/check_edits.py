#!/usr/bin/env python3
"""mod/iwd2ee/ieex_override against its records.

MANIFEST.tsv holds the SHA-256 of each file as the IWD2EE team released it;
EDITS.tsv one row per change iwd2r made since (file, lines at IWD2EE
60de546, what, why). A file that differs from the release must have a row,
and a row must name a file that differs. Exit 0 when they agree.

Usage: check_edits.py
"""

import hashlib
import os
import sys

MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                   'mod', 'iwd2ee')


def rows(name):
    with open(os.path.join(MOD, name), encoding='utf-8') as f:
        lines = [ln.rstrip('\n').split('\t') for ln in f if ln.strip()]
    return [dict(zip(lines[0], ln)) for ln in lines[1:]]


def main():
    released = {r['path']: r['sha256'] for r in rows('MANIFEST.tsv')}
    edited = {r['path'] for r in rows('EDITS.tsv')}
    wrong = []
    present = set()
    for name in sorted(os.listdir(os.path.join(MOD, 'ieex_override'))):
        path = 'ieex_override/' + name
        present.add(path)
        if path not in released:
            wrong.append('%s: not in MANIFEST.tsv' % path)
            continue
        with open(os.path.join(MOD, path), 'rb') as f:
            same = hashlib.sha256(f.read()).hexdigest() == released[path]
        if same and path in edited:
            wrong.append('%s: in EDITS.tsv, but as released' % path)
        if not same and path not in edited:
            wrong.append('%s: changed, with no row in EDITS.tsv' % path)
    for path in sorted((set(released) | edited) - present):
        wrong.append('%s: listed, but not there' % path)
    for w in wrong:
        print(w)
    print('%d files, %d edited, %d wrong' % (len(present), len(edited),
                                            len(wrong)))
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
