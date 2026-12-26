"""0x713FE0 CGameSprite::GetSelectedWeaponButton, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x713FE0, 335, 'CGameSprite', 'CGameSprite::GetSelectedWeaponButton', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
