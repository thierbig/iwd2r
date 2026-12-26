"""0x4CB1F0 CGameStatsSprite::GetFavouriteSpell(CResRef& cResSpell).

exe (thiscall ret 4): first `cResSpell = ""` (exe: operator= with the
empty literal via 0x78AD40; ours: `cResSpell = "";` out-of-line native) —
8 zero bytes into the out ref. Then one pass over the 4 CGameStatsRes
elements at this+0x24 (stride 0xE, m_cResRef at +4, m_nTimesUsed word at
+0xC): strictly-greater m_nTimesUsed > maxValue (maxValue starts 0) copies
that element's m_cResRef into the out ref (exe: thiscall operator=
0x78AC30; ours: out-of-line native).

Zero stubs; callees run natively on both sides and are invisible to the
recorded-call lane; the out ref block is compared byte-for-byte. All-zero
sets prove the "" init lane on both sides.
"""
import struct

ELEM_STRIDE = 0xE
RESREF_OFF = 0x4
USED_OFF = 0xC

CASE = {
    'name': 'CGameStatsSprite::GetFavouriteSpell',
    'short': 'out = resref of max-timesUsed spell; empty string if all zero',
    'exe': 0x4CB1F0,
    'ours': '?GetFavouriteSpell@CGameStatsSprite@@QAEXAAVCResRef@@@Z',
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
    out = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', stats, size,
                [('pRes', out, 8, 'ref')])
    m.uc.mem_write(m.this_addr, b'\x5A' * size)
    base = off['m_pSpellStats']
    for i in range(4):
        m.set_this(base + ELEM_STRIDE * i + RESREF_OFF,
                   struct.pack('<II', *inp['rr%d' % i]))
        m.set_this(base + ELEM_STRIDE * i + USED_OFF,
                   struct.pack('<h', inp['used%d' % i]))
    m.set_arg('pRes', 0, b'\x11' * 8)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'max-idx1':      dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3), rr3=(4, 4),
                          used0=1, used1=5, used2=3, used3=2),
    'tie-first-kept': dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3), rr3=(4, 4),
                           used0=4, used1=4, used2=1, used3=0),
    'single-nonzero': dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3), rr3=(4, 4),
                           used0=0, used1=0, used2=0, used3=7),
    'all-zero-empty': dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3), rr3=(4, 4),
                           used0=0, used1=0, used2=0, used3=0),
    'first-nonzero': dict(rr0=(1, 1), rr1=(2, 2), rr2=(3, 3), rr3=(4, 4),
                          used0=6, used1=2, used2=5, used3=4),
}
