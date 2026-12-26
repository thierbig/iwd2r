"""0x646230 CUIControlButtonMapNote::OnRButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 22 of the 22
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x646230, 468, 'CUIControlButtonMapNote', 'CUIControlButtonMapNote::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
