"""0x71D3D0 CGameSprite::CountItemPersonal, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x71D3D0, 162, 'CGameSprite', 'CGameSprite::CountItemPersonal')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
