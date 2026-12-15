"""Lint emu cases for hard-coded addresses of OUR build (tools/emu/cases/*.py).

Our iwd2r.exe relinks on every source change, so an ours-side address written
as a literal goes stale and the case turns DIFF/ERROR on a clean build while it
still passes on the incremental one it was written against (12-05: 18 rows
broke this way).  Ours-side addresses must come from the build: ('map', sym),
('import', name) or a PDB/layout live read.  Original-exe literals are fine:
iwd2.exe never moves.

Flags:
  1. an int literal between the exe image end (0xA21000) and the end of our
     image (OURS_END), other than the SENTINELS fill values: only our image
     lives there;
  2. an `ours` / `*_ours` dict entry whose value is an int literal in the
     image range (0x400000..0x10000000);
  3. an int literal in the image range inside an ours-only branch:
     `if side == 'ours':` / `if side != 'orig':` bodies (and their
     `side == 'orig'` else-arms), and the matching arm of `x if side == ...
     else y`.
A line ending in `# lint: ok <reason>` is exempt (a value that only looks like
an address).  Exit 1 with one line per finding.
"""
import ast
import glob
import os
import sys

IMAGE_LO, EXE_END, SCRATCH_LO = 0x400000, 0xA21000, 0x10000000
# Our image ends near 0x102C000 (machine.py); rule 1 stops at OURS_END so case
# fixture regions (0x1200000...) and test patterns above it stay legal.
OURS_END = 0x1100000
# Fill and marker values the cases use that happen to fall in our image range.
SENTINELS = {0xABCDEF, 0xC0FFEE, 0xFF00FF, 0xFFFFFF, 0x1000000, 0x1020304}


def _is_int(node):
    return (isinstance(node, ast.Constant) and isinstance(node.value, int)
            and not isinstance(node.value, bool))


def _ours_test(test):
    """True/False when `test` selects the ours/orig side, None otherwise."""
    if not (isinstance(test, ast.Compare) and len(test.ops) == 1
            and isinstance(test.left, ast.Name) and test.left.id == 'side'
            and isinstance(test.comparators[0], ast.Constant)):
        return None
    val, op = test.comparators[0].value, test.ops[0]
    if val not in ('ours', 'orig') or not isinstance(op, (ast.Eq, ast.NotEq)):
        return None
    return (val == 'ours') == isinstance(op, ast.Eq)


def _ints(nodes):
    for n in nodes:
        for sub in ast.walk(n):
            if _is_int(sub):
                yield sub


def lint_source(src, path='<case>'):
    lines = src.splitlines()
    tree = ast.parse(src, path)
    found = {}

    def flag(node, why):
        line = lines[node.lineno - 1] if node.lineno <= len(lines) else ''
        if '# lint: ok' in line:
            return
        found.setdefault((node.lineno, node.col_offset),
                         f'{path}:{node.lineno}: 0x{node.value:X} {why}')

    for node in ast.walk(tree):
        if (_is_int(node) and EXE_END <= node.value < OURS_END
                and node.value not in SENTINELS):
            flag(node, 'is past the exe image: an address in our build')
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if (isinstance(k, ast.Constant) and isinstance(k.value, str)
                        and (k.value == 'ours' or k.value.endswith('_ours'))
                        and _is_int(v) and IMAGE_LO <= v.value < SCRATCH_LO):
                    flag(v, f"is a literal for ours-side '{k.value}'; resolve it from the build")
        if isinstance(node, (ast.If, ast.IfExp)):
            sel = _ours_test(node.test)
            if sel is None:
                continue
            body = node.body if isinstance(node.body, list) else [node.body]
            other = node.orelse if isinstance(node.orelse, list) else [node.orelse]
            for n in _ints(body if sel else other):
                if IMAGE_LO <= n.value < SCRATCH_LO:
                    flag(n, 'is a literal in an ours-side branch; resolve it from the build')
    return [found[k] for k in sorted(found)]


def main(argv):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    paths = argv or sorted(glob.glob(os.path.join(root, 'tools', 'emu', 'cases', '*.py')))
    out = []
    for p in paths:
        with open(p, encoding='utf-8') as f:
            out += lint_source(f.read(), os.path.relpath(p, root))
    for line in out:
        print(line)
    print(f'emu address lint: {len(paths)} cases, {len(out)} findings')
    return 1 if out else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
