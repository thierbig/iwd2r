"""0x7123F0 CGameSpriteEquipment::CGameSpriteEquipment, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 1 of the 1
basic blocks of the original.
"""
import world

CASE = world.case(0x7123F0, 38, 'CGameSpriteEquipment', 'CGameSpriteEquipment::CGameSpriteEquipment')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
