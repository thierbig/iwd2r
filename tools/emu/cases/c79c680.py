"""0x79C680 CVidInf::GetFXSurfacePtr.

Differential checks for the FX-surface pointer getter (thiscall, one
dwFlags arg, returns IDirectDrawSurface*).  exe shape (0x79c680-0x79c6c3):

  * g_pChitin (0x8cf6d8) -> [chitin+0x91c] m_bIs3dAccelerated non-zero
    -> xor eax,eax; ret (NULL) @0x79c68f.
  * [chitin+0x178] m_bUseMirrorFX (CChitin member, not CVideo) set and
    pSurfaces[3] ([this+0xa0] -> +0xc) non-NULL @0x79c6a4:
      - dwFlags & 0x30 (test byte [esp+4],0x30 @0x79c6ab) non-zero
        -> return pSurfaces[3] @0x79c6c1;
      - zero -> return pSurfaces[2] ([edx+8] @0x79c6b2).
  * mirror clear OR surf3 NULL -> fall to 0x79c6b8: return pSurfaces[2].

ours (src/CVidInf.cpp GetFXSurfacePtr) expresses the same four exit
sites.  No stubs: the getter is pure (no callee), so the whole
comparison is return value + final state.  pSurfaces entries are
planted fake pointer VALUES (0x51510002 / 0x51510003) -- the getter
loads and returns them, never dereferences, so no surface objects are
needed; distinctive sentinels make a swapped [2]/[3] index visible.

9 sets: the 3d early-out, nomirror -> surf2, mirror x {0x30, 0x20,
0x10, 0, 0x100} flags with surf3 present (surf3 / surf3 / surf3 /
surf2 / surf2 -- 0x10 is the other in-mask bit, 0x100 proves only the
LOW byte's bits 4-5 matter to `test byte [esp+4],0x30`), mirror +
flags 0x30 with surf3 NULL (falls to surf2), and nomirror with surf2
NULL (NULL).
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::GetFXSurfacePtr',
    'short': 'fx surface ptr getter: 3d/mirror/flags matrix',
    'exe': 0x79C680,
    'ours': 'CVidInf::GetFXSurfacePtr',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'ptr',
}

FAKE2 = 0x51510002
FAKE3 = 0x51510003

# fixture keys: d3d/mirror (chitin booleans), flags (dwFlags arg),
# s2/s3 (pSurfaces[2]/[3] values; default to the sentinels).
SETS = {
    's1_d3d_null':            dict(d3d=1),
    's2_nomirror_s2':         dict(mirror=0),
    's3_mirror_flags30_s3':   dict(mirror=1, flags=0x30),
    's4_mirror_flags0_s2':    dict(mirror=1, flags=0),
    's5_mirror_flags20_s3':   dict(mirror=1, flags=0x20),
    's6_mirror_flags30_nos3': dict(mirror=1, flags=0x30, s3=0),
    's7_nomirror_nos2':       dict(mirror=0, s2=0),
    's8_mirror_flags10_s3':   dict(mirror=1, flags=0x10),
    's9_mirror_flags100_s2':  dict(mirror=1, flags=0x100),
}


def _nested(pdb, path):
    # pSurfaces lives on CVidMode; ours' PDB may file it under the base
    # record or under CVidInf (offsets are absolute within the object
    # either way since CVidMode is the primary base at 0).
    try:
        return layout.nested_offset(pdb, 'CVidInf', path)
    except KeyError:
        return layout.nested_offset(pdb, 'CVidMode', path)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    # CChitin stand-in: holds m_bIs3dAccelerated (+0x91c) and
    # m_bUseMirrorFX (+0x178) in the exe layout; g_pChitin points here.
    chitin = blk_alloc(0x1000)

    # pSurfaces array (this+0xa0 -> it): four dword slots, [2] and [3]
    # seeded with sentinels.
    psurf = blk_alloc(16)

    # dwFlags travels as a 'val' arg.
    flagscell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('dwFlags', flagscell, 4, 'val')])

    if side == 'orig':
        o = {'d3d': 0x91C, 'mirror': 0x178, 'psurfaces': 0xA0}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'd3d': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_bIs3dAccelerated')),
            'mirror': layout.nested_offset(pdb, 'CChitin',
                                           ('m_bUseMirrorFX',)),
            'psurfaces': _nested(pdb, ('pSurfaces',)),
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['d3d'], pack('<I', inp.get('d3d', 0)))
    m.uc.mem_write(chitin + o['mirror'], pack('<I', inp.get('mirror', 0)))
    m.uc.mem_write(vm + o['psurfaces'], pack('<I', psurf))
    # The exe reads pSurfaces[2] at [edx+8] and pSurfaces[3] at [edx+0xc]
    # (0x79c6a4 / 0x79c6b2); slots [0]/[4] stay zero.
    m.uc.mem_write(psurf, pack('<4I', 0, 0,
                               inp.get('s2', FAKE2),
                               inp.get('s3', FAKE3)))
    m.uc.mem_write(flagscell, pack('<I', inp.get('flags', 0)))
    return m
