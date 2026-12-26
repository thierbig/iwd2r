"""0x4CB140 CGameStatsSprite::RecordWeaponUse(const CResRef& cResWeapon).

Clone of c4cb090 (RecordSpellUse) over m_pWeaponStats: exe 0x4CB140 is the
same 33-instr shape with the array at this+0x5C (timesUsed words at
this+0x68+0xE*i). See c4cb090 for the mechanism notes.
"""
import struct

ELEM_STRIDE = 0xE      # sizeof(CGameStatsRes), static_assert-pinned
RESREF_OFF = 0x4       # CGameStatsRes::m_cResRef, pinned
USED_OFF = 0xC         # CGameStatsRes::m_nTimesUsed, pinned

CASE = {
    'name': 'CGameStatsSprite::RecordWeaponUse',
    'short': 'inc matching weapon slot; else replace min-used slot, set 1',
    'exe': 0x4CB140,
    'ours': '?RecordWeaponUse@CGameStatsSprite@@QAEXABVCResRef@@@Z',
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_pWeaponStats',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    stats = blk_alloc(size)
    cRes = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', stats, size,
                [('cRes', cRes, 8, 'ref')])
    m.uc.mem_write(m.this_addr, b'\x5A' * size)
    base = off['m_pWeaponStats']
    for i in range(4):
        m.set_this(base + ELEM_STRIDE * i + RESREF_OFF,
                   struct.pack('<II', *inp['rr%d' % i]))
        m.set_this(base + ELEM_STRIDE * i + USED_OFF,
                   struct.pack('<h', inp['used%d' % i]))
    m.set_arg('cRes', 0, struct.pack('<II', *inp['arg']))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'match-idx2-inc':     dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3),
                               rr3=(4, 4), used0=3, used1=1, used2=4,
                               used3=2, arg=(3, 3)),
    'match-idx3-last':    dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3),
                               rr3=(4, 4), used0=3, used1=1, used2=4,
                               used3=2, arg=(4, 4)),
    'all-match-first':    dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3),
                               rr3=(4, 4), used0=3, used1=1, used2=4,
                               used3=2, arg=(1, 1)),
    'no-match-min-swap':  dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3),
                               rr3=(4, 4), used0=9, used1=2, used2=7,
                               used3=5, arg=(9, 9)),
    'no-match-tie-first': dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3),
                               rr3=(4, 4), used0=2, used1=2, used2=9,
                               used3=9, arg=(9, 9)),
    'no-match-zero-slot': dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3),
                               rr3=(4, 4), used0=0, used1=5, used2=1,
                               used3=5, arg=(9, 9)),
}
