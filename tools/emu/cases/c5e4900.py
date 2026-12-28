"""0x5E4900 CScreenCharacter::OnCustomizeBiographyButtonClick, in a made-up world (tools/emu/world.py).

5 sets; the four search draws reach 16 of the 18 basic blocks of the
original. 'game-null' plants chitin.m_pObjectGame = 0 and drives the
pGame-null assert at 0x5e492c (both sides terminate in assert()); the last
miss is the dead `add esp,0x10` tail 0x5e4941 behind the noreturn UtilAssert
0x780C00.
"""
import world

CASE = world.case(0x5E4900, 274, 'CScreenCharacter', 'CScreenCharacter::OnCustomizeBiographyButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'game-null': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
