"""0x5D8680 CScreenCharacter::UpdateCharacterList, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 20 of the 25
basic blocks of the original.
No set reaches the assertions at 0x5D86D4, 0x5D86FE.
"""
import world

CASE = world.case(0x5D8680, 353, 'CScreenCharacter', 'CScreenCharacter::UpdateCharacterList')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0, 'set': {'this.m_pCharacters': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
