"""Case 0x5D2DE0 CInfTileSet::sub_5D2DE0 -- static fog-of-war 3d texture
blit walk.

Exe shape (listing /tmp/task113/5D2DE0.asm): static cdecl, no args, bare
`ret`.  Reads the CInfTileSet statics directly from the image --
m_nTextures at 0x8F2700 (re-read every iteration at 0x5D2E2C) and
m_aTextures[2700] at 0x8E7E40, stride 0x10 (TEXTURE = pack(2) {SHORT
left, top, right, bottom, x, y; TILE_CODE tileCode}) -- and per record
builds a stack CRect from R+0..R+6 (0x5D2DF9-0x5D2E0B), then calls
CVisibilityMap::BltFogOWar3d cdecl (0x553D00, `add esp,0x10` caller
cleanup at 0x5D2E30) with x = movsx word[R+8], y = movsx word[R+0xA]
(0x5D2E0E/0x5D2E16), &stack-rect, &R+0xC tileCode.  count <= 0 skips
(`mov eax,[0x8F2700]` + jle at 0x5D2DE5/EA).

Ours loops the same statics (src/CInfinity.h:72-73, resolved live
through the build PDB -- never a literal) and calls the same
BltFogOWar3d.

Stub lane: BltFogOWar3d is hooked on BOTH sides under one name so the
call stream compares call count, x/y values and the tileCode bytes.
arg_cstr derefs arg3 (tileCode&, image-pointer that can never compare as
a raw token); arg2 (stack CRect&) is derefed too in the positive sets --
record coords are chosen with a nonzero low byte and a zero second byte
so the dword NUL-terminates and left/top/right/bottom are distinguishable
byte tokens (a member swap flips the token).  The negative-x/y set turns
the rect deref off: a negative LONG's bytes are FF FF FF FF, no NUL, and
the trailing stack garbage differs across sides -- x/y sign extension is
still compared as exact 32-bit values there (same movsx codegen shape the
rect fields take).
"""

import re
import struct
import subprocess
from pathlib import Path

import layout

CASE = {
    'name': 'CInfTileSet::sub_5D2DE0',
    'short': 'fog-of-war 3d blit walk over the static TEXTURE table',
    'exe': 0x5D2DE0,
    'ours': 'CInfTileSet::sub_5D2DE0',
    'convention': 'cdecl',          # static member: no this
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'blt_orig': 0x553D00,       # CVisibilityMap::BltFogOWar3d
        'blt_ours': 'CVisibilityMap::BltFogOWar3d',
    },
    'returns': 'void',
}

# EXTERNAL class statics: these are S_GDATA32 records in the PDB globals
# stream (`llvm-pdbutil-18 dump -globals`, demangled display form, probed
# from the build PDB -- NOT invented).  layout.our_data_symbols cannot
# resolve them: it parses only S_LDATA32 (file-scope statics) and raises
# KeyError on external class statics.  Same section math as
# our_data_symbols: VA = image_base + sections[sec-1][1] + offset(decimal).
_G_NAMES = ('CInfTileSet::m_nTextures', 'CInfTileSet::m_aTextures')
_G_CACHE = {}


def _gdata_syms(pdb, pe):
    """{name: VA} for the two external CInfTileSet statics, resolved live
    from the build PDB globals stream."""
    if pdb not in _G_CACHE:
        lines = subprocess.run([layout.PDBUTIL, 'dump', '-globals',
                                str(pdb)],
                               capture_output=True, text=True,
                               check=True).stdout.splitlines()
        syms = {}
        for i, line in enumerate(lines):
            mm = re.match(r'^\s*\d+ \| S_GDATA32 \[size = \d+\] `([^`]+)`\s*$',
                          line)
            if mm is None or i + 1 >= len(lines):
                continue
            am = re.search(r'addr = (\d{4}):(\d+)', lines[i + 1])
            if am is not None:
                syms[mm.group(1)] = (int(am.group(1), 10),
                                     int(am.group(2), 10))
        _G_CACHE[pdb] = syms
    syms = _G_CACHE[pdb]
    out = {}
    for name in _G_NAMES:
        sec, off = syms[name]       # KeyError = missing from build PDB, loud
        out[name] = pe.image_base + pe.sections[sec - 1][1] + off
    return out


def _rec(left, top, right, bottom, x, y, code):
    return dict(left=left, top=top, right=right, bottom=bottom, x=x, y=y,
                code=code)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'orig':
        cnt = 0x8F2700           # exe literal: CInfTileSet::m_nTextures
        arr = 0x8E7E40           # exe literal: CInfTileSet::m_aTextures
    else:
        syms = _gdata_syms(pdb, pe)
        cnt = syms[_G_NAMES[0]]
        arr = syms[_G_NAMES[1]]

    # static cdecl: the "this" slot is a dead dummy block
    anchor = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'cdecl', anchor, CASE['this_size'], [])

    # BltFogOWar3d stub: cdecl, 4 stack args, caller cleans (`add esp,0x10`).
    # arg_cstr derefs the CRect& and the TILE_CODE& -- pointers into each
    # side's own stack/image can never compare as raw tokens.
    m.add_stub({'name': 'CVisibilityMap::BltFogOWar3d', 'kind': 'code',
                'addr': addrs['blt_' + side], 'conv': 'cdecl', 'nargs': 4,
                'pop': 0,
                'arg_cstr': [None, None, inp.get('deref_rect', True), True],
                'default': {'ret': 0}})

    # Pre-start priming of the static table: the write hook registers at
    # start(), so none of this enters the compared write lanes.  The exe
    # re-reads the count every iteration (0x5D2E2C), so one store drives
    # the whole walk.
    recs = inp['recs'][:inp['n']] if inp['n'] > 0 else []
    m.uc.mem_write(cnt, struct.pack('<i', inp['n']))
    for i, r in enumerate(recs):
        m.uc.mem_write(arr + 0x10 * i, struct.pack(
            '<hhhhhh4s', r['left'], r['top'], r['right'], r['bottom'],
            r['x'], r['y'], r['code']))
    return m


SETS = {
    # count 0: no calls at all (exe jle at 0x5D2DEA, ours loop guard)
    't1-empty': {'n': 0, 'recs': ()},
    # count -1: signed <= 0 guard, no calls
    't2-negative-count': {'n': -1, 'recs': ()},
    # three records: left/top/right/bottom each a distinct nonzero byte so
    # the rect arg_cstr token pins member order; tileCode NUL-terminated on
    # the 4th byte (tileSE) so the cstr token is the first three bytes
    't3-three': {'n': 3, 'deref_rect': True, 'recs': (
        _rec(0x41, 0x42, 0x43, 0x44, 10, 20, b'\xa1\xa2\xa3\x00'),
        _rec(0x51, 0x52, 0x53, 0x54, 30, 40, b'\xb1\xb2\xb3\x00'),
        _rec(0x61, 0x62, 0x63, 0x64, 50, 60, b'\xc1\xc2\xc3\x00'),
    )},
    # negative x/y: movsx sign-extension compared as exact 32-bit arg
    # values; rect bytes not derefed (negative LONGs never NUL-terminate)
    't4-negative-xy': {'n': 2, 'deref_rect': False, 'recs': (
        _rec(0x15, 0x25, 0x35, 0x45, -1, -2, b'\xd1\xd2\xd3\x00'),
        _rec(0x16, 0x26, 0x36, 0x46, -300, -400, b'\xe1\xe2\xe3\x00'),
    )},
    # single record with maximal-ish shorts (still positive, nonzero low
    # byte, zero second byte for the rect cstr token)
    't5-one-large': {'n': 1, 'deref_rect': True, 'recs': (
        _rec(0x0101, 0x0202, 0x0303, 0x0404, 0x7f7f, 0x0100,
             b'\xf1\xf2\xf3\x00'),
    )},
}
