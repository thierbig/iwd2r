"""0x467720 CGameAIBase::DetectSecretDoor, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x467720, 347, 'CGameAIBase', 'CGameAIBase::DetectSecretDoor')

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 36},
    'draw-4': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
