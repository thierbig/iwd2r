"""0x558870 CWorldMap::CWorldMap() -- ctor, no stubs (evidence
docs/evidence/558870.md; listing /tmp/task204/a558870.txt).

exe shape (thiscall ret 0, this in ecx):
  call CResRef::CResRef (0x78a960) on m_cResRef [this] -- resref zeroed
  duplicated zero stores: [this+8]=0 (m_cHeader.m_nMapCount) and
  [this+0xc]=0 (m_cHeader.m_nMapOffset) each written twice
  (0x55887d-0x55889a), then m_pData [this+0x10] = 0, m_ppAreas
  [this+0x14] = 0, m_ppLinks [this+0x18] = 0.

Ours (src/CWorldMap.cpp:9) mirrors the duplication literally (the
m_cHeader stores really are doubled in our source, matching the exe
binary).  The CResRef default ctor runs REAL on both sides (exe
0x78a960; ours ??0CResRef@@QAE@XZ -- memset(m_resRef,0,8)) so the
member-init traffic is compared, not stubbed.  No stubs at all
(callee-free ctor tripwire, c558870/Callees:None pattern).

One set: the ctor takes no input.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CWorldMap::CWorldMap',
    'short': 'CWorldMap::CWorldMap',
    'exe': 0x558870,
    'ours': ('map', '??0CWorldMap@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    return m


SETS = {
    # no input: one set covers the whole ctor
    'ctor': {},
}
