#!/usr/bin/env python3
"""Cross-check the struct offsets IWD2EE's Lua uses against our layout.

    python3 -I tools/ieex/offset_check.py PDB_X86 [--helper-json FILE] [--out FILE]

Reads docs/ieex/struct-offsets.tsv (tools/ieex/inventory.py: every
`IEex_Read*/Write*(base + 0xOFF)` the boot-reachable Lua does, attributed to
a class by its base variable) and, for each (class, offset):

  ours     the member of our Win32 layout (PDB_X86, the MSVC x86 build's
           iwd2r.pdb, laid against the exe) whose bytes cover the offset
  helper   the member of IEexHelper's engine_structs.h (Bubb13's exact exe
           layout) that covers it, from --helper-json: the {"layouts":
           {class: {path: offset}}} tools/ieex_layout_check.py's clang pass
           produces

and classifies it:

  agree         both cover it with a member that starts at the same offset
  ours-finer    our member starts after IEexHelper's last one before the
                offset: IEexHelper has no name there (its dump has offsets,
                not sizes), ours does - consistent as far as it can tell
  ours-array    IEexHelper names a member inside one of our arrays
                (field_X[n], m_pad[n]): the bytes are there, unnamed
  differs       IEexHelper names a member that starts inside one of our
                scalar or class members: the two layouts disagree there,
                and the exe decides which one is wrong
  ours-gap      our layout has no named member there (padding, a field_X
                array the access lands inside is still `inside`, see below)
  beyond        the offset is past our sizeof: our class is too small
  helper-only / ours-only / no-class   one side or both lack the class
  file-format   a resource file record (ITM/SPL bytes): layout-independent

Writes docs/ieex/struct-offsets-check.tsv and prints a summary.
"""
import bisect
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'third_party'))
sys.path.insert(0, HERE)
from ie_pdb2linux.msf import MsfFile          # noqa: E402
from ie_pdb2linux.tpi import TypeStream       # noqa: E402
from ie_pdb2linux import model as M           # noqa: E402
import gen_layout                             # noqa: E402


def ours(pdb):
    game = gen_layout.game_classes()
    with open(pdb, 'rb') as f:
        msf = MsfFile(f.read())
    model = M.Model(TypeStream(msf.stream(2)))
    out = {}
    for u in model.udts:
        if u.name in game and not u.incomplete and u.name not in out:
            rows = []
            for path, _leaf, off, t, mem in gen_layout.flatten(u):
                sz = gen_layout.w32_size(t) or 1
                if mem.bit_len is not None:
                    sz = max(1, (mem.bit_pos + mem.bit_len + 7) // 8) if hasattr(mem, 'bit_pos') else 4
                kind = 'array' if isinstance(t, M.Array) else 'class' if isinstance(t, M.Udt) else \
                    'pointer' if isinstance(t, M.Pointer) else 'scalar'
                rows.append((off, sz, path, kind))
            if u.own_vfptr or any(getattr(b, 'virtual', False) for b in u.bases):
                rows.append((0, 4, '(vfptr)', 'pointer'))
            rows.sort()
            out[u.name] = (u.win_size, rows)
    return out


def covering(rows, off):
    """The member whose bytes hold `off` (the last such in offset order: the
    innermost of a union run), or None."""
    best = None
    for o, sz, path, kind in rows:
        if o > off:
            break
        if off < o + sz:
            best = (o, sz, path, kind)
    return best


def helper_cover(members, off):
    """IEexHelper's dump has offsets only: the member starting at or before
    `off` with the greatest offset."""
    items = sorted((o, p) for p, o in members.items())
    offs = [o for o, _ in items]
    i = bisect.bisect_right(offs, off) - 1
    return items[i] if i >= 0 else None


def main():
    args = sys.argv[1:]
    hj = out = None
    if '--helper-json' in args:
        i = args.index('--helper-json')
        hj = args[i + 1]
        del args[i:i + 2]
    if '--out' in args:
        i = args.index('--out')
        out = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    out = out or os.path.join(ROOT, 'docs', 'ieex', 'struct-offsets-check.tsv')
    layouts = ours(args[0])
    helper = json.load(open(hj))['layouts'] if hj else {}
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'docs', 'ieex', 'struct-offsets.tsv'))]
    head, rows = rows[0], rows[1:]
    stat = collections.Counter()
    stat_sites = collections.Counter()
    with open(out, 'w') as f:
        f.write('class\toffset\tsites\tstatus\tours_member\tours_member_off\tours_kind\thelper_member\thelper_member_off\tbase_vars\n')
        merged = collections.defaultdict(lambda: [0, set()])
        for r in rows:
            cls, base, _off, coff, rd, wr = r[:6]
            if cls == '?' or coff.startswith('-'):
                continue
            k = (cls, int(coff, 16))
            merged[k][0] += int(rd) + int(wr)
            merged[k][1].add(base)
        for (cls, off), (sites, bases) in sorted(merged.items()):
            om = hm = None
            if cls.startswith('file:'):
                status = 'file-format'
            else:
                o = layouts.get(cls)
                h = helper.get(cls)
                if o:
                    size, mrows = o
                    om = covering(mrows, off) if off < size else None
                if h:
                    hm = helper_cover(h, off)
                if not o and not h:
                    status = 'no-class'
                elif not o:
                    status = 'helper-only'
                elif off >= o[0]:
                    status = 'beyond'
                elif not om:
                    status = 'ours-gap'
                elif not h:
                    status = 'ours-only'
                elif not hm or hm[0] == om[0]:
                    status = 'agree'
                elif om[0] > hm[0]:
                    status = 'ours-finer'
                elif om[3] == 'array':
                    status = 'ours-array'
                else:
                    status = 'differs'
            stat[status] += 1
            stat_sites[status] += sites
            f.write('\t'.join([
                cls, f'0x{off:X}', str(sites), status,
                om[2] if om else '', f'0x{om[0]:X}' if om else '', om[3] if om else '',
                hm[1] if hm else '', f'0x{hm[0]:X}' if hm else '',
                ','.join(sorted(bases))]) + '\n')
    print('offset_check: (class, offset) pairs / Lua access sites by status')
    for k in sorted(stat, key=lambda k: -stat_sites[k]):
        print(f'  {k:12} {stat[k]:5} {stat_sites[k]:6}')
    print(f'wrote {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
