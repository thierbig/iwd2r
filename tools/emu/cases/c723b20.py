"""0x723B20 CGameSpriteLastUpdate::Initialize, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x723B20, 198, 'CGameSpriteLastUpdate', 'CGameSpriteLastUpdate::Initialize')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pPath': 0, 'this.field_76': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
