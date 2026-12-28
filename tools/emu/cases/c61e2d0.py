"""0x61E2D0 CUIControlButtonCharGenHairSkinColor::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 21 of the 22
basic blocks of the original.

draw-6 pins this.m_nID to 5 so the exe switch arm 0x61e32e
(pCreateChar->m_nRange = CVIDPALETTE_RANGE_MINOR_CLOTH, store 1 at
[esi+0x56e]) runs -- the arm no plain seed reaches (seeds carry
m_nID 2..4). The exe jump table at 0x61e420 decodes to
m_nID 2->0x61e313 (store 6 HAIR), 3->0x61e31c (3 SKIN),
4->0x61e325 (2 MAIN_CLOTH), 5->0x61e32e (1 MINOR_CLOTH), exactly
ours' case 2/3/4/5 with the same constants. The 22nd block,
0x61e34d, is the dead add esp,0x10 behind the noreturn UtilAssert
0x780c00 (assert block 0x61e337 itself reached by seeds with
m_nID outside 2..5 -> EQUAL(assert), push 0x375c = 14172 matches
ours' comment), structurally dark.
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
    'draw-6': {'seed': 8, 'set': {'this.m_nID': 5, 'GetShare#0.ret': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
