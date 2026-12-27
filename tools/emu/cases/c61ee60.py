"""0x61EE60 CUIControlButtonCharGenColorChoice::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 30 of the 35
basic blocks of the original.
No set reaches the assertions at 0x61EF34, 0x61F08D. No set reaches 0x61EF20.
"""
import world

CASE = world.case(0x61EE60, 606, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::Render')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 1, 'set': {'this.m_pPalette': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 33},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 20},
    'draw-7': {'seed': 22},
    # decal-render-0: m_pDecal->Render returns FALSE, so the UTIL_ASSERT at
    # 0x61F08D (line 14620) fires -- no draw ever pinned the stub ret.
    'decal-render-0': {'seed': 5, 'set': {'CVidCell::Render#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
