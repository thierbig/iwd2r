"""0x475330 CGameArea::OnDeactivation, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x475330, 272, 'CGameArea', 'CGameArea::OnDeactivation')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
