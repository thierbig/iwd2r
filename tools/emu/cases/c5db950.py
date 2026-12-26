"""0x5DB950 CScreenCharacter::GetPartyInformation, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x5DB950, 290, 'CScreenCharacter', 'CScreenCharacter::GetPartyInformation')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
