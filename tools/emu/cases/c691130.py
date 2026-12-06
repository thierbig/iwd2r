"""0x691130 CScreenWorld::GetActivePanelID(this) -- the active UI panel id.

Evidence docs/evidence/691130.md: `mov eax,[ecx+0xEA4]; ret` -- plain
dword load of the base CScreenWorld panel state (no derived-class
override in the exe body; CInfButtonArray callers inline this exact
load, src/CInfButtonArray.cpp:2978).  Ours (src/CScreenWorld.cpp:4035)
`return field_EA4;` with the /* 0EA4 */ offset (src/CScreenWorld.h:169).
field_mapped through CScreenWorld; each set seeds field_EA4 at that
side's own offset.  Sets cover zero, the in-range panel id, and -1.

Regression fix (2026-12-05): the CASE pinned pdb_sizeof 4596 (the
record that matched ours' LANDING codegen mov eax,[ecx+0xea0]).  The
main layout move shifted ours' CScreenWorld so the live codegen now
reads [ecx+0xea4] (verified: ?GetActivePanelID@CScreenWorld@@QAEHXZ at
RVA 0x3b8440 = VA 0x7B9440), while the pinned 4596 record still put
field_EA4 at 0xEA0 -- the fixture seeded one dword below where ours
actually reads, so set2/set3 returned 0 (c422c50 stale-pin pattern,
now stale in the other direction).  The pin is dropped: layout.py's
highest-index pick (c552f532a) gives field_EA4@0xEA4, matching the
live code; the exe's 0xEA4 is a frozen listing literal.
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
