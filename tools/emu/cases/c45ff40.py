"""0x45FF40 CGameAIBase::SendTrigger, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 16
basic blocks of the original.
"""
import world

CASE = world.case(0x45FF40, 362, 'CGameAIBase', 'CGameAIBase::SendTrigger')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
