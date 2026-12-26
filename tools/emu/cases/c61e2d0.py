"""0x61E2D0 CUIControlButtonCharGenHairSkinColor::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 20 of the 22
basic blocks of the original.
No set reaches 0x61E32E.
"""
import world

CASE = world.case(0x61E2D0, 335, 'CUIControlButtonCharGenHairSkinColor', 'CUIControlButtonCharGenHairSkinColor::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 8, 'set': {'GetShare#0.ret': 4}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 527},
    'draw-4': {'seed': 8, 'set': {
        'GetShare#0.ret': 4,
        'SummonPopup#0.ret': 3,
        'chitin.m_pEngineCreateChar.m_nGameSprite': 3,
    }},
    'draw-5': {'seed': 8, 'set': {
        'GetShare#0.ret': 4,
        'SummonPopup#0.ret': 3,
        'chitin.m_pEngineCreateChar.m_nGameSprite': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
