"""0x4CB090 CGameStatsSprite::RecordSpellUse(const CResRef& cResSpell).

exe (33 instrs, thiscall ret 4): loop index 0..3 over the 4 CGameStatsRes
elements at this+0x24 (stride 0xE, CResRef at +4, m_nTimesUsed word at +0xC,
all static_assert-pinned in src/CGameStatsSprite.h):
  * full 8-byte CResRef match (exe: two dword compares inlined;
    ours: CResRef::operator== out-of-line, native) -> inc the element's
    m_nTimesUsed word, break.
  * else min-track: strictly-less m_nTimesUsed updates (minValue starts at
    SHORT_MAX, so the first element with used < 0x7fff seeds minIndex).
Loop exhaustion (index == 4, no break) -> CResRef::operator= the argument
into the min element's m_cResRef and set its m_nTimesUsed = 1 (exe: sret
CResRef::operator= 0x78AC30, ret 8; ours: out-of-line native).

Zero stubs; the only difference in shape is exe-inline vs ours-out-of-line
CResRef compare/assign, which the recorded-call lane cannot see (only
STUBBED callees are recorded) and the final state absorbs.
"""
import struct

ELEM_STRIDE = 0xE      # sizeof(CGameStatsRes), static_assert-pinned
RESREF_OFF = 0x4       # CGameStatsRes::m_cResRef, pinned
USED_OFF = 0xC         # CGameStatsRes::m_nTimesUsed, pinned

CASE = {
    'name': 'CGameStatsSprite::RecordSpellUse',
    'short': 'inc matching spell slot; else replace min-used slot, set 1',
    'exe': 0x4CB090,
    'ours': '?RecordSpellUse@CGameStatsSprite@@QAEXABVCResRef@@@Z',
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_pSpellStats',),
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
    base = off['m_pSpellStats']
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
