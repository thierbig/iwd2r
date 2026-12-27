"""0x66BBE0 CScreenSpellbook::OnRestButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original. draw-2 plants chitin.m_pObjectGame = 0 to
fire the pGame-NULL assertion at 0x66BC36 (id 0x9b5, __LINE__ 2485),
which plain draws never reach. The last miss 0x66BC4B is the dead
add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x66BBE0, 268, 'CScreenSpellbook', 'CScreenSpellbook::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
