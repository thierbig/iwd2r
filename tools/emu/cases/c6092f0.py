"""0x6092F0 CScreenCreateChar::UpdateCharacterList, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 20 of the 25
basic blocks of the original.
No set reaches the assertions at 0x609344, 0x60936E.
"""
import world

CASE = world.case(0x6092F0, 353, 'CScreenCreateChar', 'CScreenCreateChar::UpdateCharacterList')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 8, 'set': {'this.m_pCharacters': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
