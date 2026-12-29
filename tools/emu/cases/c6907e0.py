"""0x6907E0 CScreenWorld::AddGold, in a made-up world (tools/emu/world.py).

4 sets; they reach 4 of the 5 basic blocks of the original.
draw-3 plants chitin.m_pObjectGame = 0 (the exe reads it at [chitin+0x1c54]
before anything else), so both sides fire the pGame != NULL assert at
0x6907F0 (id 0x13be, InfScreenWorld.cpp line 5054) and end EQUAL(assert).
No set reaches 0x690805: it is only the add esp,0x10 tail behind the
noreturn CUtil::UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x6907E0, 56, 'CScreenWorld', 'CScreenWorld::AddGold')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 31, 'set': {'chitin.m_pObjectGame': 0,}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
