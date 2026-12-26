"""0x5ED390 CUIControlEditCharacter::OnEditReturn, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5ED390, 264, 'CUIControlEditCharacter', 'CUIControlEditCharacter::OnEditReturn')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
