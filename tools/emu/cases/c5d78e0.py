"""0x5D78E0 CScreenCharacter::OnPortraitLClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
No set reaches 0x5D7947, 0x5D795B.
"""
import world

CASE = world.case(0x5D78E0, 202, 'CScreenCharacter', 'CScreenCharacter::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 0, 'set': {'arg0': 5, 'chitin.m_pObjectGame.m_nCharacters': 6}},
    'draw-4': {'seed': 0, 'set': {'arg0': 2, 'chitin.m_pObjectGame.m_nCharacters': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
