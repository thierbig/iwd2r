"""0x73EA80 CGameSprite::MoveToObjectFormation, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 42 of the 44
basic blocks of the original. The null-target and too-heavy sets drive
the two early ACTION_ERROR guards (73eaa6, 73eabb), group-of-7 raises
CAIGroup::GetCount past 6 so the count > 6 arm at 73eb00 keeps the real
count instead of clamping to 6.

plain=True: the fixture-planted m_terrainTable bytes can hold a dword
that lands inside the OURS stack page only (the sides run at different
stack addresses), so the value namer names it 'stack' on one side and
splits the changed run list differently although the bytes are equal
(seed 521 hit that with terrain byte 0x08 at new#0+0x1c).

new-0-null and new-1-null drive the two allocation-failure arms — a set
pinning new#k.ret: 0 makes the k-th operator new return NULL
(m_new honours the pin) — 73eccc/73ecda lose the CSearchRequest itself,
73ed5d/73ed64/73ed6a lose the POINT[1] array and take the request back
down (dtor 0x549290, operator delete 0x7fc984). curdest-chain drives
73ec68, the m_currentSearchRequest test of the already-heading-there
chain: seed 0 computes ptDest (1912, 6), so m_curDest pinned to exactly
that, m_pos pinned outside that cell, field_5618 = 1, m_pPath = NULL
and m_currentSearchRequest non-NULL keeps the big-if's last disjunct
false and walks 73ec50/73ec5a/73ec68 to its return at 73eda6.

Two blocks stay unreached on purpose: 73eb70/73ed2d are the dead
`add esp,0x10` continuations after the noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x73EA80, 833, 'CGameSprite', 'CGameSprite::MoveToObjectFormation', clean=True,
                  plain=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 19},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-5': {'seed': 5, 'set': {'GetOffsets#0.ret': 0}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 4},
    'null-target': {'seed': 0, 'set': {'arg0': 0}},
    'too-heavy': {'seed': 0, 'set': {'this.m_derivedStats.m_nEncumberance': 2}},
    'group-of-7': {'seed': 0,
                   'set': {'chitin.m_pObjectGame.m_group.m_memberList.count': 7}},
    'terrain-521': {'seed': 521},
    'new-0-null': {'seed': 0, 'set': {'new#0.ret': 0}},
    'new-1-null': {'seed': 0, 'set': {'new#1.ret': 0}},
    'curdest-chain': {'seed': 0, 'set': {'this.m_curDest.0': 0x778, 'this.m_curDest.4': 6,
                                         'this.m_pos.0': 0x4000, 'this.m_pos.4': 0x4000,
                                         'this.field_5618': 1, 'this.m_pPath': 0,
                                         'this.m_currentSearchRequest': 0x20000000}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
