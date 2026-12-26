"""0x716540 CGameSprite::GetSongsButtonList, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 27
basic blocks of the original.
"""
import world

CASE = world.case(0x716540, 392, 'CGameSprite', 'CGameSprite::GetSongsButtonList', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
