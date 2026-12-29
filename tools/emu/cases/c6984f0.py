"""0x6984F0 CScreenWorld::OnRestButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 21 of the 22
basic blocks of the original.
draw-4 plants chitin.m_pObjectGame = 0; the original reads
[chitin+0x1c54] at 0x69853F, so both sides fire the pGame != NULL
assert 0x698549 (id 0x3055, InfScreenWorld.cpp:12373) and end
EQUAL(assert).  The one missed block 0x69855E is the dead
add esp,0x10 right behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x6984F0, 419, 'CScreenWorld', 'CScreenWorld::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 31, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
