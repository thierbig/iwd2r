"""0x71F760 CGameSprite::GetName, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
"""
import world

CASE = world.case(0x71F760, 190, 'CGameSprite', 'CGameSprite::GetName')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
