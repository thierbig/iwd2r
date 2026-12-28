"""0x69CC10 CScreenWorldMap::GetAreaRect, in a made-up world (tools/emu/world.py).

4 sets; they reach 20 of the 21 basic blocks of the original.
'game-null' plants chitin.m_pObjectGame = 0 and drives the pGame-null
assert at 0x69CC53 (line 2768) on both sides.
The one block still missed is the dead `add esp,0x10` tail 0x69CC68
behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x69CC10, 526, 'CScreenWorldMap', 'CScreenWorldMap::GetAreaRect')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
