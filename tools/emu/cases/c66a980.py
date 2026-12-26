"""0x66A980 CScreenSpellbook::UpdateMainPanel, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 157 of the 192
basic blocks of the original.
"""
import world

CASE = world.case(0x66A980, 2624, 'CScreenSpellbook', 'CScreenSpellbook::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 19},
    'draw-6': {'seed': 0},
    'draw-7': {'seed': 1},
    'draw-8': {'seed': 15},
    'draw-9': {'seed': 0, 'set': {'this.m_nClassIndex': 3, 'CGameSprite->GetAIType#0.ret': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
