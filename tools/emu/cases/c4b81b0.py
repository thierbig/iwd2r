"""0x4B81B0 CGameEffectCreateWeapon::ApplyEffect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 43
basic blocks of the original.
"""
import world

CASE = world.case(0x4B81B0, 962, 'CGameEffectCreateWeapon', 'CGameEffectCreateWeapon::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'arg0.m_equipment.m_items[42]': 0}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
