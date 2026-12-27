"""0x73EA80 CGameSprite::MoveToObjectFormation, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 36 of the 44
basic blocks of the original. The null-target and too-heavy sets drive
the two early ACTION_ERROR guards (73eaa6, 73eabb), group-of-7 raises
CAIGroup::GetCount past 6 so the count > 6 arm at 73eb00 keeps the real
count instead of clamping to 6.

plain=True: the fixture-planted m_terrainTable bytes can hold a dword
that lands inside the OURS stack page only (the sides run at different
stack addresses), so the value namer names it 'stack' on one side and
splits the changed run list differently although the bytes are equal
(seed 521 hit that with terrain byte 0x08 at new#0+0x1c).

Eight blocks stay unreached on purpose: 73eb70/73ed2d are the dead
`add esp,0x10` continuations after the noreturn UtilAssert 0x780c00;
73eccc/73ecda/73ed5d/73ed64/73ed6a are the two allocation-failure
arms — the m_new stub's action (world.sh.place) always succeeds, so no
set can make it return NULL; and 73ec68 (the m_currentSearchRequest
load in the new-path decision) is only entered when the sprite's group
slot, pos grid, curDest grid and the arg point all chain into the
fall-through — a straight-line load+test whose branch targets
(73eda6/73ec76) the sets already cover.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
