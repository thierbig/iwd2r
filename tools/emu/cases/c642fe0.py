"""0x642FE0 CUIControlButtonMapAreaMap::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 28
basic blocks of the original.
No set reaches 0x643044, 0x643095.

Left out: halves of negative numbers (a shift in the original, a division in
ours).
"""
import world

CASE = world.case(0x642FE0, 414, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
