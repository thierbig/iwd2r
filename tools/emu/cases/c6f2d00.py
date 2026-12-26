"""0x6F2D00 CGameStatsSprite::~CGameStatsSprite.

exe (SEH frame, TIB writes dropped by the keep() lane): plain ret after two
destruct_array calls — m_pWeaponStats (this+0x5C) first, then m_pSpellStats
(this+0x24), 4 elements of 0xE bytes each, element dtor 0x78E730 = bare
`ret`.  VC6 emits no vptr stores in destructors, so the exe writes NOTHING
to the object.

ours: same two array destructions, but ours' CGameStatsRes derives from
CObject (polymorphic — see docs/evidence/4CAE30.md: the ctor stores the
element vtable), so modern MSVC resets each element vptr through
~CGameStatsRes -> ~CObject (final value per element: ??_7CObject@@6B@).
That is required C++ semantics ours cannot suppress; removing the CObject
base would shrink sizeof(CGameStatsRes) 0xE -> 0xA and move every pinned
CGameStatsSprite offset — a forbidden layout change.

Carve-out (not compared): the 8 element vptr dwords at elem+0.  The case
zero-seeds them on both sides; with vptr_norm=True ours' vtable-valued
stores normalize to the same zeros the exe leaves.  In a live object the
slots hold the CGameStatsRes vtable the ctor stored, and the memory is
freed immediately after this dtor — the intermediate vptr value is never
observable.  Everything else must compare byte-for-byte.
"""
import struct

CASE = {
    'name': 'CGameStatsSprite::~CGameStatsSprite',
    'short': 'dtor: two array teardowns; element vptr lane carved out',
    'exe': 0x6F2D00,
    'ours': '??1CGameStatsSprite@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_pSpellStats', 'm_pWeaponStats'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
    'vptr_norm': True,
}

VPTR_SLOTS = [0xE * i for i in range(4)]  # elem+0 within each array


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    stats = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', stats, size, [])
    m.uc.mem_write(m.this_addr, bytes([inp['fill']]) * size)
    for base in (off['m_pSpellStats'], off['m_pWeaponStats']):
        for slot in VPTR_SLOTS:
            m.set_this(base + slot, b'\x00\x00\x00\x00')
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    return m


SETS = {
    'fill-5a': dict(fill=0x5A),
    'fill-ff': dict(fill=0xFF),
    'fill-a7': dict(fill=0xA7),
}
