"""0x757720 CGameSprite::GiveEquipmentToParty, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 35 of the 38
basic blocks of the original.
"""
import world

CASE = world.case(0x757720, 659, 'CGameSprite', 'CGameSprite::GiveEquipmentToParty', clean=True)

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
