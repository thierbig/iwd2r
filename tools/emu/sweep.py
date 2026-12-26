#!/usr/bin/env python3
"""Regression sweep -- re-runs every emu case whose evidence row is a
trace measurement and fails if any input set is not EQUAL.

Evidence rows measured by the differential emulator carry front matter

    kind: trace
    trace_source: emu c<addr> orig:<sha256> ours:<sha256> at:<commit>
                  sets=N equal=N

(docs/evidence/<ADDR>.md, written by tools/emu/evidence.py).  Each of
those rows was all-EQUAL when it landed; this script discovers them,
relays the matching tools/emu/cases/c<addr>.py modules through
tools/emu/run.py in the emulation venv (exactly what oracle.py's `emu`
subcommand does), and exits nonzero if any row's verdicts no longer
hold -- the layout-drift class of regression this repaired in task 94b
(frozen ours-side offsets vs the live build PDB/map).

    python3 -I tools/emu/sweep.py             # every traced row
    python3 -I tools/emu/sweep.py 0x571B30    # a subset
    python3 -I tools/emu/sweep.py --jobs 8    # same rows, 8 run.py processes

NOT wired into tools/gates.sh -- the controller decides that.

Exit status: 0 every traced set EQUAL, 1 any DIFF/ERROR (or a traced
row whose case module is gone, or whose verdict lines contradict
run.py's own summary), 2 usage/setup failure (bad address, no traced
rows, missing venv, run.py died before its summary line).  Stdlib only,
like oracle.py: it runs under the system python3 -I and relays into
$IWD2R_HOME/emu-venv for Unicorn.
"""

import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent          # tools/emu
REPO = HERE.parent.parent                       # repository root
EVIDENCE = REPO / 'docs' / 'evidence'
IWD2R_HOME = os.environ.get('IWD2R_HOME') \
    or os.path.expanduser('~/.local/share/iwd2r')
EMU_VENV = os.path.join(IWD2R_HOME, 'emu-venv')
VENV_SETUP = 'tools/emu/setup.sh'

# The emu trace_source evidence.py writes (trace_source() asserts this
# shape): `emu c<hex> orig:<64hex> ours:<64hex> at:<7..40hex> sets=N equal=N`.
TRACE_SOURCE = re.compile(
    r'^emu (c[0-9a-f]+) orig:[0-9a-f]{64} ours:[0-9a-f]{64}'
    r' at:[0-9A-Fa-f]{7,40} sets=(\d+) equal=\2$')
# One per-set verdict line from run.py: `0xADDR <short> <set>: VERDICT`
# plus a space and detail when the verdict is not EQUAL.  The set name
# never contains a space; EQUAL may carry a suffix (EQUAL(state)).
SET_LINE = re.compile(
    r'^0x([0-9A-Fa-f]+) (.+) (\S+): (EQUAL\S*|DIFF|ERROR)(?: (.*))?$')
# A case whose setup failed: `0xADDR <short>: ERROR <detail>` -- no set
# name at all, the case's whole SETS dict counted as ERROR.
SETUP_LINE = re.compile(r'^0x([0-9A-Fa-f]+) (.+): ERROR (.*)$')
SUMMARY_LINE = re.compile(
    r'^emu: (\d+) cases, (\d+) sets: (\d+) EQUAL, (\d+) DIFF, (\d+) ERROR$')


def parse_trace_sources(evidence_dir):
    """{case_token: [(addr_int, path), ...]} for rows an emu case measures.

    A row qualifies when its front matter says `kind: trace` AND its
    trace_source matches the emu shape above; frida and other sources
    are other harnesses' measurements, not ours to re-run.
    """
    traced = {}
    for md in sorted(Path(evidence_dir).glob('*.md')):
        lines = md.read_text(errors='replace').split('\n')
        if not lines or lines[0].strip() != '---':
            continue                     # no front matter at all
        try:
            end = lines[1:].index('---') + 1
        except ValueError:
            continue                     # unterminated front matter
        kind = source = None
        for line in lines[1:end]:
            name, _, value = line.partition(':')
            if name.strip() == 'kind':
                kind = value.strip().strip('"\'')
            elif name.strip() == 'trace_source':
                source = value.strip().strip('"\'')
        if kind != 'trace' or source is None:
            continue
        m = TRACE_SOURCE.match(source)
        if m:
            traced.setdefault(m.group(1), []).append(
                (int(m.group(1)[1:], 16), md))
    return traced


def parse_verdicts(stdout):
    """Parse tools/emu/run.py stdout into per-set verdicts.

    Returns (verdicts, summary): verdicts maps an address (int) to a
    list of (setname, verdict, detail) -- setname '' for a case-setup
    ERROR line (which carries no set name); summary is the closing
    `emu: N cases, M sets: ...` counts dict, or None when run.py died
    before printing one.
    """
    verdicts, summary = {}, None
    for line in stdout.splitlines():
        m = SET_LINE.match(line)
        if m:
            verdicts.setdefault(int(m.group(1), 16), []).append(
                (m.group(3), m.group(4), m.group(5) or ''))
            continue
        m = SETUP_LINE.match(line)
        if m:
            verdicts.setdefault(int(m.group(1), 16), []).append(
                ('', 'ERROR', m.group(3)))
            continue
        m = SUMMARY_LINE.match(line)
        if m:
            summary = {'cases': int(m.group(1)), 'sets': int(m.group(2)),
                       'EQUAL': int(m.group(3)), 'DIFF': int(m.group(4)),
                       'ERROR': int(m.group(5))}
    return verdicts, summary


def run_rows(tokens):
    """One run.py process over `tokens`; returns the CompletedProcess."""
    return subprocess.run(
        [os.path.join(EMU_VENV, 'bin', 'python'), '-I', str(HERE / 'run.py')]
        + ['0x%x' % int(t[1:], 16) for t in tokens],
        cwd=str(REPO), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True)


def sweep(traced, addrs, echo=print, jobs=1):
    """Run `addrs` (a list of case tokens, c<hex>); return (bad, summary).

    bad is a list of (token, setname, verdict, detail) for every verdict
    that is not EQUAL; missing is the same shape for traced rows whose
    case module is gone from tools/emu/cases/ (the row can no longer be
    re-measured -- a finding, not a pass, and kept separate so the
    parse guard below only counts verdicts run.py actually produced).
    """
    bad, missing = [], []
    runnable = []
    for token in addrs:
        if (HERE / 'cases' / (token + '.py')).exists():
            runnable.append(token)
        else:
            for addr, path in traced[token]:
                missing.append((token, '', 'ERROR',
                                'case module tools/emu/cases/%s.py is gone '
                                '(%s)' % (token, path.name)))
    if not runnable:
        return bad, missing, None
    # Rows are independent and run.py writes no shared file, so they can be
    # split over several processes; every chunk must report its own summary.
    jobs = max(1, min(jobs, len(runnable)))
    chunks = [runnable[i::jobs] for i in range(jobs)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        procs = list(pool.map(run_rows, chunks))
    verdicts, summary = {}, {}
    for proc in procs:
        part, counts = parse_verdicts(proc.stdout)
        if counts is None:
            echo('sweep: run.py produced no summary line (rc=%d)'
                 % proc.returncode)
            for line in proc.stderr.strip().splitlines()[-8:]:
                echo('sweep: %s' % line)
            return None, None, None           # setup failure, not a verdict
        verdicts.update(part)
        for key, value in counts.items():
            summary[key] = summary.get(key, 0) + value
    for token in runnable:
        addr = int(token[1:], 16)
        sets = verdicts.get(addr)
        if not sets:
            bad.append((token, '', 'ERROR', 'no verdict line at all'))
            continue
        for setname, verdict, detail in sets:
            if not verdict.startswith('EQUAL'):
                bad.append((token, setname, verdict, detail))
    return bad, missing, summary


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Re-run every emu-traced evidence row; fail on any '
                    'non-EQUAL set.')
    ap.add_argument('addrs', nargs='*',
                    help='restrict to these hex addresses (0x571B30)')
    ap.add_argument('--jobs', type=int, default=1, metavar='N',
                    help='split the rows over N run.py processes (default 1)')
    args = ap.parse_args(argv)
    traced = parse_trace_sources(EVIDENCE)
    if not traced:
        print('sweep: no kind:trace rows with an emu trace_source under %s'
              % EVIDENCE, file=sys.stderr)
        return 2
    if args.addrs:
        selected = []
        for a in args.addrs:
            try:
                addr = int(a, 16)
            except ValueError:
                print('sweep: bad hex address %r' % a, file=sys.stderr)
                return 2
            token = 'c%x' % addr
            if token not in traced:
                print('sweep: 0x%X has no kind:trace emu evidence row'
                      % addr, file=sys.stderr)
                return 2
            selected.append(token)
    else:
        selected = sorted(traced, key=lambda t: int(t[1:], 16))
    if not os.path.exists(os.path.join(EMU_VENV, 'bin', 'python')):
        print('sweep: no emulation venv at %s (make it with %s)'
              % (EMU_VENV, VENV_SETUP), file=sys.stderr)
        return 2
    bad, missing, summary = sweep(traced, selected, jobs=args.jobs)
    if bad is None:
        return 2
    # Two-way parse guard: the verdict lines and run.py's own summary
    # must tell the same story, or the parser is lying to the caller.
    # (Missing-module entries never ran, so they stay out of this.)
    n_diff = sum(1 for _, _, v, _ in bad if v == 'DIFF')
    n_err = sum(1 for _, _, v, _ in bad if v == 'ERROR')
    if summary['DIFF'] != n_diff or summary['ERROR'] < n_err:
        print('sweep: verdict parse disagrees with run.py summary '
              '(parsed %d DIFF/%d ERROR, summary %d/%d)'
              % (n_diff, n_err, summary['DIFF'], summary['ERROR']),
              file=sys.stderr)
        return 2
    if bad and not (summary['DIFF'] or summary['ERROR']):
        print('sweep: verdict parse found failures run.py counted as clean',
              file=sys.stderr)
        return 2
    for token, setname, verdict, detail in bad + missing:
        if setname:
            print('sweep: FAIL 0x%X %s: %s %s'
                  % (int(token[1:], 16), setname, verdict, detail))
        else:
            print('sweep: FAIL 0x%X %s' % (int(token[1:], 16), detail))
    print('sweep: %d traced rows, %d sets: %d EQUAL, %d FAIL'
          % (len(selected), summary['sets'], summary['EQUAL'],
             len(bad) + len(missing)))
    return 1 if (bad or missing) else 0


if __name__ == '__main__':
    sys.exit(main())
