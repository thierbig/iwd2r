"""0x559580 CWorldMap::GetNumAreas(DWORD nMap) -> DWORD (evidence
docs/evidence/559580.md; listing /tmp/task204/a559580.txt).

exe shape (thiscall ret 4, nMap [esp+4]):
  mov edi,ecx; cmp esi,[edi+8] (m_cHeader.m_nMapCount); jb ok
  else UTIL_ASSERT 0x780c00(0x215, 0x8ae980, 0x8ae9ec, 0) -- DELIBERATE
  DEVIATION arm, NOT driven (ours' UtilAssert is __declspec(noreturn),
  the exe's returns and falls through; ours passes its own
  __LINE__/__FILE__ literals).  In-range sets only; the assert arm is
  documented in the row report.
  ok: mov ecx,[edi+0x10] (m_pData); eax = m_pData + nMap*0xB8
  (lea x2/shl/sub, shl 3, sub); eax = [eax+0x20] (m_nAreas); ret 4.

Ours (src/CWorldMap.cpp:312) is the same guard + m_pData[nMap].m_nAreas.
m_nAreas is planted at the per-side live CWorldMapData offset (exe
0x20) inside read-only 0xB8 blobs; the returned area count is the
compared payload.

SETS cover: nonzero count, zero count (valid world with no areas),
first and last map of a four-map world.
"""

import struct
from pathlib import Path

EXE_COUNT = 0x8              # cmp esi,[edi+8] (m_cHeader.m_nMapCount)
EXE_PDATA = 0x10             # mov ecx,[edi+0x10] (m_pData)
EXE_NAREAS = 0x20            # mov eax,[eax+0x20] (m_nAreas)
MAP_STRIDE = 0xB8            # CWorldMapData stride

CASE = {
    'name': 'CWorldMap::GetNumAreas',
    'short': 'CWorldMap::GetNumAreas',
    'exe': 0x559580,
    'ours': ('map', '?GetNumAreas@CWorldMap@@QAEII@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': ('m_pData',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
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

    if side == 'orig':
        nareas = EXE_NAREAS
    else:
        import layout
        d = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                               'CWorldMapData')
        nareas = d['m_nAreas'][0]
        assert nareas == EXE_NAREAS, nareas
    m.uc.mem_write(data0 + inp['nMap'] * MAP_STRIDE + nareas,
                   struct.pack('<I', inp['areas']))
    return m


SETS = {
    # nonzero area count on first map
    'areas7': dict(nMap=0, count=4, areas=7),
    # zero-area map (valid empty world map)
    'areas0': dict(nMap=0, count=4, areas=0),
    # last map boundary
    'map3-last': dict(nMap=3, count=4, areas=0x1234),
    # single-map world
    'single': dict(nMap=0, count=1, areas=1),
}
