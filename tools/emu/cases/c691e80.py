"""0x691E80 CScreenWorld::StartDeathReaction, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 24 of the 35
basic blocks of the original.
No set reaches 0x691EED, 0x691FB6, 0x691FCC, 0x691FD3, 0x691FDA, 0x691FE1,
0x691FE8, 0x691FEA (CGameSprite::GetSound), 0x691FFC (CGameSprite::GetLength),
0x692011, 0x69202C (CGameObjectArray::ReleaseShare).
"""
import world

CASE = world.case(0x691E80, 528, 'CScreenWorld', 'CScreenWorld::StartDeathReaction')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
