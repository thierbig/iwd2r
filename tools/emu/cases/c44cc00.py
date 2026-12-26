"""0x44CC00 CGameObject::DoAIUpdate(active, counter) -> BOOLEAN.

Pure arithmetic gate (exe listing 0x44cc00-0x44cc23): !active -> FALSE
(0x44cc06 je); else read m_AISpeed byte [this+0x6a] zero-extended and
m_id [this+0x5c], compute (counter & m_AISpeed) == (m_id & m_AISpeed)
-- the exe's 0x44cc14/0x44cc16 and-ed pair -- and FALSE on cmp mismatch
(0x44cc1a jne), else TRUE.  ours (src/CGameObject.cpp:367) is the same
expression.  No calls on either side; the comparison surface is the u8
return.  stdcall ret 8 on both sides (Machine gets the convention from
the case table).  Sets drive active=0 (the earlyout), the equal-mask
hit, both mismatch shapes, m_AISpeed 0 (always equal), 0xFF (full byte),
a negative counter (sign bits ride the AND), and an m_id with the high
bit set.
"""

import struct

CASE = {
    'name': 'CGameObject::DoAIUpdate',
    'short': 'AI tick gate: (counter & m_AISpeed) == (m_AISpeed & m_id)',
    'exe': 0x44CC00,
    'ours': 'CGameObject::DoAIUpdate',
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x6E,
    'members': ('m_id', 'm_AISpeed'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    b_act = blk_alloc(4)
    b_cnt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('active', b_act, 4, 'val'),
                 ('counter', b_cnt, 4, 'val')])

    m.set_this(off['m_id'], struct.pack('<I', inp['id'] & 0xFFFFFFFF))
    m.set_this(off['m_AISpeed'], struct.pack('<B', inp['speed']))
    return m


SETS = {
    # inactive: earlyout regardless of the mask arithmetic
    'inactive': dict(active=0, counter=8, speed=8, id=8),
    # equal masks -> TRUE
    'mask-hit': dict(active=1, counter=8, speed=8, id=8),
    # mask equal but counter bit pattern differs from id -> FALSE
    'counter-miss': dict(active=1, counter=0, speed=8, id=8),
    'id-miss': dict(active=1, counter=24, speed=8, id=8),
    # m_AISpeed 0: both ANDs are 0 -> always TRUE
    'speed-zero': dict(active=1, counter=0x12345678, speed=0, id=0x87654321),
    # m_AISpeed 0xFF: full-byte equality required
    'speed-ff-hit': dict(active=1, counter=0xAB, speed=0xFF, id=0xAB),
    'speed-ff-miss': dict(active=1, counter=0xAB, speed=0xFF, id=0xAC),
    # negative counter: sign bits ride the AND (0xFFFFFFFF & 0x0F == 0x0F)
    'counter-negative-hit': dict(active=1, counter=-1, speed=0x0F, id=0x2F),
    # m_id high bit set, speed keeps only the sign bit -> TRUE
    'id-highbit': dict(active=1, counter=0x80, speed=0x80, id=0x80000008),
}
