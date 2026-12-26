"""0x5E8460 CScreenCharacter::OnCharacterItemSelect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 34 of the 43
basic blocks of the original.
"""
import world

CASE = world.case(0x5E8460, 530, 'CScreenCharacter', 'CScreenCharacter::OnCharacterItemSelect')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 1, 'set': {'this.m_pCharacters': 0}},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
