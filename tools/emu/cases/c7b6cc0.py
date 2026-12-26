"""0x7B6CC0 CVidBlitter::SoftMirrorRow(pDest, pSrc, nBytes).

exe 0x7B6CC0 (thiscall, this unused [ebp-4]@0x7b6cc7, ret 0xc @0x7b6dba):
mirrors a 16bpp row word-for-word, compiled as a halfswapped dword loop
(ror eax,0x10 @0x7b6cf9) plus byte tails off the dword cursor:
  dest&3==0: sub edi,4 @0x7b6ce4, esi=pSrc+nBytes-4 @0x7b6ce7,
    dwords 0x7b6cf1..0x7b6d00, tails by nBytes&3 @0x7b6d02 (2 -> 0x7b6d7f
    writes dest[(n&~3)] = src[0]; 3 -> 0x7b6d79 fallthrough adds
    dest[(n&~3)+1] = src[1] wait, order: 0x7b6d79 [edi+6], 0x7b6d7f
    [edi+4], 0x7b6d85 [edi+5] = src[(n&3)..])
  dest&3==2: 0x7b6d13 counts ecx = nBytes-4+2, leading word
    [esi+4] -> dest[0] @0x7b6d53/0x7b6d5a, joins the dword loop
    @0x7b6cf1, tail residue edx = (nBytes-2)&3 @0x7b6d51, same tails
    @0x7b6d66
  dest&3 odd, nBytes>=4: 0x7b6d77 -> 0x7b6d8f pushes and calls
    CUtil::UtilAssert 0x780c00, then returns WITHOUT writing (waived:
    ours has the assert-free per-pixel port, see evidence parity_waiver)
  nBytes<4 (any alignment): 0x7b6d1d/0x7b6cdf jb -> 0x7b6d30 -> shared
    small path 0x7b6d33 (esi-=2, edi-=4) with the same tails.
The tail single-steps one byte: for an odd trailing word only its LOW
byte is written (high byte keeps its prior content), and WHICH word that
is depends on the destination's alignment: aligned fires the tail iff
nBytes&3==2 (word count odd), the dest&3==2 arm fires it iff
(nBytes-2)&3==2 (word count even).

Ours src/CVidBlitter.cpp SoftMirrorRow is the per-word mirror (no split,
no assert) -- same bytes for every fully-written row.  This case pins
the byte-exact behavior including the stale-high-byte quirk (fixed in
ours: the loop leaves the quirk byte unwritten instead of writing the
full word).  Sets cover the dword body, every reachable tail shape
(nBytes&3==2 small/mid/large, both misaligned arms, both word-count
parities at dest&3==2) and the empty row.  nBytes odd is never driven:
row byte counts are 2*width, always even, and the exe tails there read
outside the row (src[-1] @0x7b6d79 for nBytes==3) -- waived.  The
assert arm is waived (exe writes nothing, ours writes the mirror).

No stub drives control flow; the driven diversity is nBytes/alignment
itself (visible as different write sets per set with --verbose).  A
UtilAssert stub is parked on the orig side only for safety.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidBlitter::SoftMirrorRow',
    'short': 'blitter-softmirrorrow',
    'exe': 0x7B6CC0,
    'ours': ('map', '?SoftMirrorRow@CVidBlitter@@SAXPAEPBEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'utilassert': 0x780C00,   # exe CUtil::UtilAssert (never driven)
    },
}

BUFSZ = 0x40


def build(side, inp, pe, addrs, ctx):
    # unicorn only loads in the emu venv -- import inside build (case contract)
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # exe is thiscall (hidden this, unused); ours is a static member (cdecl)
    conv = 'thiscall' if side == 'orig' else 'cdecl'

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    dst = blk_alloc(BUFSZ) + inp['mis']   # dest alignment under test
    src = blk_alloc(BUFSZ)
    ncell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], conv, this, CASE['this_size'],
                [('pDest', dst, BUFSZ - inp['mis'], 'ref'),
                 ('pSrc', src, BUFSZ, 'ref'),
                 ('nBytes', ncell, 4, 'val')])
    m.set_arg('nBytes', 0, struct.pack('<I', inp['n']))
    m.uc.mem_write(dst, b'\xaa' * (BUFSZ - inp['mis']))
    m.uc.mem_write(src, bytes(range(0x10, 0x10 + BUFSZ)))

    if side == 'orig':
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['utilassert'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 1}})
    return m


SETS = {
    'n0-empty':      dict(n=0, mis=0),
    'n2-small':      dict(n=2, mis=0),
    'n4-onedword':   dict(n=4, mis=0),
    'n6-tail2':      dict(n=6, mis=0),
    'n16-body':      dict(n=16, mis=0),
    'n18-tail2':     dict(n=18, mis=0),
    'n8d2-tail2':    dict(n=8, mis=2),
    'n18d2-full':    dict(n=18, mis=2),
    'n20d2-tail2':   dict(n=20, mis=2),
    'n22d2-full':    dict(n=22, mis=2),
}
