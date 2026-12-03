"""0x691130 CScreenWorld::GetActivePanelID(this) -- the active UI panel id.

Evidence docs/evidence/691130.md: `mov eax,[ecx+0xEA4]; ret` -- plain
dword load of the base CScreenWorld panel state (no derived-class
override in the exe body; CInfButtonArray callers inline this exact
load, src/CInfButtonArray.cpp:2978).  Ours (src/CScreenWorld.cpp:4035)
`return field_EA4;` with the /* 0EA4 */ offset (src/CScreenWorld.h:169).
field_mapped through CScreenWorld; each set seeds field_EA4 at that
side's own offset.  Sets cover zero, the in-range panel id, and -1.
"""

import struct

CASE = {
    'name': 'CScreenWorld::GetActivePanelID',
    'short': 'ScreenWorld::GetActivePanelID',
    'exe': 0x691130,
    'ours': '?GetActivePanelID@CScreenWorld@@QAEHXZ',
    'convention': 'thiscall',
    'this_class': 'CScreenWorld',
    'this_size': 0xEA8,         # exe max annotation 0xEA4 (+4)
    'pdb_sizeof': 4596,         # codegen record ti=115188 (field_EA4@0xEA0,
                                # matches our mov eax,[ecx+0xea0] @0x7B7780);
                                # stale-TU ti=27991 sizeof 4604 has it @0xEA8
    'members': ('field_EA4',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xEA8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xEA8, [])
    m.set_this(ctx['off'][side]['field_EA4'],
               struct.pack('<i', inp['field_EA4']))
    return m


SETS = {
    'set1-zero':    dict(field_EA4=0),
    'set2-panel':   dict(field_EA4=7),
    'set3-neg-one': dict(field_EA4=-1),
}
