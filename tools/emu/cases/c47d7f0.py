"""0x47D7F0 DoAIUpdate, /OPT:ICF-folded body (CGameContainer / CGameDoor).

Evidence docs/evidence/47D7F0.md: the exe folds CGameContainer::DoAIUpdate
and CGameDoor::DoAIUpdate onto ONE body (objdump 0x47d7f0:
8a 44 24 04 / 84 c0 / 74 19 / 8b 54 24 08 / 33 c0 / 8a 41 6a /
8b 49 5c / 23 c8 / 23 c2 / 3b c1 / 75 05 / b0 01 / c2 08 00 /
32 c0 / c2 08 00): gate on the BOOLEAN active stack arg at [esp+4],
then compare (counter & m_AISpeed) == (m_AISpeed & m_id) reading the
BYTE m_AISpeed at CGameObject+0x6A and the LONG m_id at +0x5C, TRUE in
AL, `ret 8` (two dword stack args, this in ecx).  Ours keeps one
source-level copy per class (src/CGameContainer.cpp:382, then
src/CGameDoor.cpp added by task 106d); this case drives the CGameDoor
copy -- the bodies are identical text, so one symbol covers the folded
body.  this_size 0x710 comes from src/CGameDoor.h's extent comment rule:
last member int at 0x70A ends 0x70E, 4-aligned exe sizeof 0x710 (the
function reads only +0x5C/+0x6A, so the fixture extent is the header's,
not a measured new-size).  returns 'u8'.
"""

import struct

CASE = {
    'name': 'CGameDoor::DoAIUpdate',
    'short': 'Door::DoAIUpdate(47D7F0)',
    'exe': 0x47D7F0,
    'ours': 'CGameDoor::DoAIUpdate',
    'convention': 'thiscall',
    'this_class': 'CGameDoor',
    'this_size': 0x710,
    'members': ('m_id', 'm_AISpeed'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    off = ctx['off'][side]
    this = blk_alloc(0x710)
    act = blk_alloc(4)
    cnt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x710,
                [('active', act, 4, 'val'), ('counter', cnt, 4, 'val')])
    m.set_arg('active', 0, struct.pack('<I', inp['active']))
    m.set_arg('counter', 0, struct.pack('<I', inp['counter']))
    m.set_this(off['m_id'], struct.pack('<I', inp['id']))
    m.set_this(off['m_AISpeed'], struct.pack('<B', inp['speed']))
    return m


SETS = {
    # hit: counter & speed == speed & id
    'set1-hit':        dict(active=1, counter=0x0A, speed=0x02, id=0x02),
    # miss: 0x08 != 0x02
    'set2-miss':       dict(active=1, counter=0x08, speed=0x0A, id=0x02),
    # inactive gate wins
    'set3-inactive':   dict(active=0, counter=0x02, speed=0x02, id=0x02),
    # nonzero id masked away by speed
    'set4-id-masked':  dict(active=1, counter=0x07, speed=0x07, id=0x00),
    # zero speed makes both sides zero
    'set5-speed-zero': dict(active=1, counter=0x00, speed=0x00, id=0x1234),
    # wide dwords, both bytes of m_AISpeed's neighbours untouched
    'set6-wide':       dict(active=2, counter=0x12345678, speed=0x0F, id=0x87654321),
}
