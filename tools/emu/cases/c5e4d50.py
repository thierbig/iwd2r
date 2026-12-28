"""0x5E4D50 CScreenCharacter::OnExportButtonClick, in a made-up world (tools/emu/world.py).

5 sets; the four search draws reach 19 of the 21 basic blocks of the
original. 'game-null' plants chitin.m_pObjectGame = 0 and drives the
pGame-null assert at 0x5e4d7c (both sides terminate in assert()); the last
miss is the dead `add esp,0x10` tail 0x5e4d91 behind the noreturn UtilAssert
0x780C00.
"""
import world

CASE = world.case(0x5E4D50, 304, 'CScreenCharacter', 'CScreenCharacter::OnExportButtonClick')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 3},
    'game-null': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
