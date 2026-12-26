"""0x460110 CGameAIBase::Shout, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 26
basic blocks of the original.
"""
import world

CASE = world.case(0x460110, 492, 'CGameAIBase', 'CGameAIBase::Shout')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 20},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
