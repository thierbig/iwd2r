"""0x79C5F0 CVidInf::GetFXSurface.

Differential checks for the FX-surface index getter (thiscall,
(INT& nSurface, DWORD dwFlags), returns BOOL).  exe shape
(0x79c5f0-0x79c673):

  * g_pChitin (0x8cf6d8) -> [chitin+0x91c] m_bIs3dAccelerated set
    -> mov [ecx],0 (nSurface=0 @0x79c604, ecx=[esp+8]=arg1) and FALSE
    at the shared tail 0x79c60a (pop esi; ret 8).
  * every other path stores the -1 default FIRST -- mov dword ptr
    [edx],0xffffffff @0x79c614 (edx=[esp+8]) -- before the mirror
    test, so TRUE paths write [-1, n] and the FALSE tails write [-1].
  * [chitin+0x178] m_bUseMirrorFX (CChitin member) and pSurfaces[3]
    ([this+0xa0]+0xc, test @0x79c629-632) select:
      - mirror + surf3 non-NULL + dwFlags & 0x30 (test byte
        [esp+0xc],0x30 @0x79c636) -> nSurface=3 @0x79c653, TRUE;
      - mirror + surf3 non-NULL + flags clear -> nSurface=2 @0x79c644,
        TRUE;
      - otherwise the pSurfaces[2] check: non-NULL -> nSurface=2
        @0x79c66f, TRUE; NULL -> FALSE at 0x79c60a (-1 already stored).

ours (src/CVidInf.cpp GetFXSurface) was FIXED to match (commit
dd370dfa2): the exe stores the -1 default before the mirror test, so
ours now does too -- s6/s7 (FALSE tails after the early store) are the
probes that the store survived MSVC scheduling: pre-fix ours wrote
nothing to nSurface on those paths (the caller's sentinel 0x77777777
survived), the exe writes -1.  Write-sequence order ([-1, n]) is
compared directly; the nSurface cell travels as a 'ref' arg seeded
with the sentinel so every store is observable.

9 sets: the 3d early-out ([0], FALSE), nomirror surf2 ([-1,2]), mirror
x {0x30, 0x10, 0, 0x100} flags with surf3 present ([-1,3] / [-1,3] /
[-1,2] / [-1,2] -- 0x10 is the other in-mask bit, 0x100 proves only
the LOW byte's bits 4-5 matter to `test byte [esp+0xc],0x30`), mirror
+ 0x30 with surf3 NULL (falls to [-1,2]), nomirror with surf2 NULL
([-1], FALSE), and mirror + 0x30 with both NULL ([-1], FALSE -- hits
the shared FALSE tail after the early store).
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::GetFXSurface',
    'short': 'fx surface index: [-1,n] store-then-select matrix',
    'exe': 0x79C5F0,
    'ours': 'CVidInf::GetFXSurface',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

FAKE2 = 0x51510002
FAKE3 = 0x51510003
NS_SENTINEL = 0x77777777

# fixture keys: d3d/mirror (chitin booleans), flags (dwFlags arg),
# s2/s3 (pSurfaces[2]/[3] values).
SETS = {
    's1_d3d_zero':            dict(d3d=1),
    's2_nomirror_s2':         dict(mirror=0),
    's3_mirror_flags30_s3':   dict(mirror=1, flags=0x30),
    's4_mirror_flags0_s2':    dict(mirror=1, flags=0),
    's5_mirror_flags30_nos3': dict(mirror=1, flags=0x30, s3=0),
    's6_nomirror_nos2':       dict(mirror=0, s2=0),
    's7_mirror_nosurf':       dict(mirror=1, flags=0x30, s3=0, s2=0),
    's8_mirror_flags10_s3':   dict(mirror=1, flags=0x10),
    's9_mirror_flags100_s2':  dict(mirror=1, flags=0x100),
}


def _nested(pdb, path):
    # pSurfaces lives on CVidMode (primary base at 0); fall back to the
    # base record if ours' PDB files it there.
    try:
        return layout.nested_offset(pdb, 'CVidInf', path)
    except KeyError:
        return layout.nested_offset(pdb, 'CVidMode', path)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    # CChitin stand-in: +0x91c m_bIs3dAccelerated, +0x178
    # m_bUseMirrorFX; g_pChitin points here.
    chitin = blk_alloc(0x1000)

    # pSurfaces array: [2]/[3] seeded with sentinels (loaded, returned
    # as index decisions' inputs, never dereferenced).
    psurf = blk_alloc(16)

    # nSurface out-param: pushed by address ('ref'), seeded so both the
    # -1 default and the n store are observable in the write sequence.
    nscell = blk_alloc(4)

    # dwFlags travels as a 'val' arg.
    flagscell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('pns', nscell, 4, 'ref'), ('dwFlags', flagscell, 4, 'val')])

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
    # The exe reads pSurfaces[3] at [edx+0xc] (0x79c629) and
    # pSurfaces[2] at [edx+8]; slots [0]/[4] stay zero.
    m.uc.mem_write(psurf, pack('<4I', 0, 0,
                               inp.get('s2', FAKE2),
                               inp.get('s3', FAKE3)))
    m.uc.mem_write(nscell, pack('<I', NS_SENTINEL))
    m.uc.mem_write(flagscell, pack('<I', inp.get('flags', 0)))
    return m
