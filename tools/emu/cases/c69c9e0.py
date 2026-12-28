"""0x69C9E0 CScreenWorldMap::StopWorldMap, in a made-up world (tools/emu/world.py).

5 sets; they reach 27 of the 28 basic blocks of the original.
'game-null' plants chitin.m_pObjectGame = 0 and drives the pGame-null
assert at 0x69CA78 (line 2646) on both sides.
The one block still missed is the dead `add esp,0x10` tail 0x69CA8D
behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x69C9E0, 347, 'CScreenWorldMap', 'CScreenWorldMap::StopWorldMap', skip=('m_delete',))

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0, 'set': {'this.m_bInControl': 1}},
    'draw-2': {'seed': 21},
    'draw-3': {'seed': 2},
    'game-null': {'seed': 6, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
