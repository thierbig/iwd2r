"""0x691C70 CScreenWorld::GetNewViewSize, in a made-up world (tools/emu/world.py).

5 sets: 4 draws found by the search in that module, plus one that pins
m_waitingOnResize = 0 (the exe's byte at this+0xF36, which nonzero takes the
early m_newViewSize-return arm and never reads the game), m_visibleArea = 0
and m_gameAreas[0] = 0 so GetVisibleArea() returns NULL and 0x691CE2 counts
— the defaults arm, which copies stru_8E79B8 into the result. The world
never draws a chitin-owned pointer as NULL on its own, so no seed could
reach it. They reach all 6 basic blocks of the original.
"""
import world

CASE = world.case(0x691C70, 159, 'CScreenWorld', 'CScreenWorld::GetNewViewSize')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 9},
    'null-area': {'seed': 0, 'set': {'this.m_waitingOnResize': 0,
                                     'chitin.m_pObjectGame.m_visibleArea': 0,
                                     'chitin.m_pObjectGame.m_gameAreas[0]': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
