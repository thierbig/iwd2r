"""0x559490 CWorldMap::GetMap(DWORD nMap) -> CWorldMapData* (evidence
docs/evidence/559490.md; listing /tmp/task204/a559490.txt).

exe shape (thiscall ret 4, nMap [esp+4]):
  cmp esi,[this+8] (m_cHeader.m_nMapCount); jb ok
  else UTIL_ASSERT 0x780c00(0x1c5, 0x8ae980, 0x8ae9ec, 0) -- DELIBERATE
  DEVIATION arm, NOT driven: ours' UtilAssert is __declspec(noreturn)
  (src/CUtil.h) while the exe's 0x780c00 RETURNS and falls through into
  the guarded body; ours also passes its own __LINE__/__FILE__ string
  literals.  In-range sets only below; the assert arm is documented in
  the row report instead of being forced to match.
  ok: mov ecx,[this+0x10] (m_pData); eax = m_pData + nMap*0xB8
  (lea x2/shl/sub = *23 then *8); ret 4.

Ours (src/CWorldMap.cpp:285) is the same guard + &(m_pData[nMap]).
Both sides run the real function; m_pData is planted at the per-side
live offset (exe 0x10) and the 0xB8 CWorldMapData blobs behind it are
read-only -- the returned element address is the compared payload.

SETS cover: first map, middle map of four, last map (boundary), and a
single-map world at index 0.
"""

import struct
from pathlib import Path

EXE_COUNT = 0x8              # cmp esi,[edi+8] (m_cHeader.m_nMapCount)
EXE_PDATA = 0x10             # mov ecx,[edi+0x10] (m_pData)
MAP_STRIDE = 0xB8            # CWorldMapData stride, exe lea/shl chain

CASE = {
    'name': 'CWorldMap::GetMap',
    'short': 'CWorldMap::GetMap',
    'exe': 0x559490,
    'ours': ('map', '?GetMap@CWorldMap@@QAEPAVCWorldMapData@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': ('m_pData',),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nmap_b = blk_alloc(4)
    data0 = blk_alloc(MAP_STRIDE * inp['count'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMap', nmap_b, 4, 'val')])
    m.set_arg('nMap', 0, struct.pack('<I', inp['nMap']))

    off = ctx['off'][side]
    assert off['m_pData'] == EXE_PDATA, off
    m.set_this(EXE_COUNT, struct.pack('<I', inp['count']))
    m.set_this(EXE_PDATA, struct.pack('<I', data0))
    return m


SETS = {
    # first map of a four-map world
    'map0': dict(nMap=0, count=4),
    # middle map
    'map1': dict(nMap=1, count=4),
    # last map (upper guard boundary)
    'map3-last': dict(nMap=3, count=4),
    # single-map world, index 0
    'single': dict(nMap=0, count=1),
}
