"""0x5C72D0 CInfGame::GetGameSpyCharacterInformation, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x5C72D0, 354, 'CInfGame', 'CInfGame::GetGameSpyCharacterInformation')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
