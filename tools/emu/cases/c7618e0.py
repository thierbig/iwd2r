"""0x7618E0 CGameSprite::DropItem, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x7618E0, 175, 'CGameSprite', 'CGameSprite::DropItem', ours=('map', '?DropItem@CGameSprite@@QAEFPAVCItem@@@Z'))

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
