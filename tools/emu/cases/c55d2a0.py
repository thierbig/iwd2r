"""0x55D2A0 CGameAnimationType84EEB8::IsMirroring().

Three-instruction compare (survey-101c row 0x55d2a0): movzx ax,[this+
0x5E6]; cmp WORD [this+0x5E4],ax; setg -- m_currentBamDirection >
m_extendDirectionTest, signed on the zero-extended BYTE.  Pure field
read: no calls, no writes, nothing stubbed.  The pair is planted at
each side's LIVE offset (ctx['off']: exe from the src headers, ours
from the build PDB -- nothing pinned).  Task 107 packed the base class;
ours' derived class still compiles at default alignment, a uniform +2
(ours m_currentBamDirection 0x5E6 vs exe 0x5E4, see task-103g-report),
so the plants stay per-side.  The return is pinned by the sets: gt /
lt / equal / negative SHORT (equal and negative both give 0 through
setg's strict >).
"""

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::IsMirroring',
    'short': 'CGameAnimationType84EEB8::IsMirroring',
    'exe': 0x55d2a0,
    'ours': ('map', '?IsMirroring@CGameAnimationType84EEB8@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x680,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # per-side live offsets: run.py fills ctx['off'] from the src headers
    # (exe) and the build PDB (ours); nothing pinned.
    off = ctx['off'][side]
    dir_off = off['m_currentBamDirection']
    ext_off = off['m_extendDirectionTest']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(this + dir_off, struct.pack('<h', inp['dir']))
    m.uc.mem_write(this + ext_off, struct.pack('<B', inp['ext']))
    return m


SETS = {
    'gt': dict(dir=3, ext=1),
    'lt': dict(dir=1, ext=3),
    'eq': dict(dir=2, ext=2),
    'neg': dict(dir=-2, ext=0),
}
