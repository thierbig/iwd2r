"""0x665820 CUIControlButtonSinglePlayerPortrait::Render, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 29 of the 33
basic blocks of the original.
No set reaches 0x66591C (CResRef::CResRef), 0x66592A, 0x66594A, 0x6659A8.
"""
import world

CASE = world.case(0x665820, 638, 'CUIControlButtonSinglePlayerPortrait', 'CUIControlButtonSinglePlayerPortrait::Render')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 13},
    'draw-6': {'seed': 1, 'set': {'Render#0.ret': 3, 'this.m_bActive': 1, 'this.m_nRenderCount': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
