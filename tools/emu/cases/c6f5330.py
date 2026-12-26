"""0x6F5330 CGameSprite::sub_6F5330, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 126 of the 179
basic blocks of the original.
"""
import world

CASE = world.case(0x6F5330, 3259, 'CGameSprite', 'CGameSprite::sub_6F5330', clean=True, range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 164, 'set': {'CVariableHash->FindKey#2.ret': 0}},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 939, 'set': {'CVariableHash->FindKey#1.ret': 0}},
    'draw-3': {'seed': 268, 'set': {'CVariableHash->FindKey#0.ret': 0}},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 6},
    'draw-6': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
