"""0x5C76B0 CInfGame::MultiplayerSetCharacterCreationLocation, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 21 of the 23
basic blocks of the original.
"""
import world

CASE = world.case(0x5C76B0, 372, 'CInfGame', 'CInfGame::MultiplayerSetCharacterCreationLocation')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
