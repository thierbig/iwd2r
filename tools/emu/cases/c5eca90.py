"""0x5ECA90 CUIControlButtonCharacterBiographyRevert::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 25 of the 27
basic blocks of the original.
'engine-null' (chitin.m_pEngineCharacter: 0) drives the pCharacter
assertion at 0x5ECAC8, 'game-null' (chitin.m_pObjectGame: 0) the pGame
assertion at 0x5ECAF0, both EQUAL(assert); the add esp,0x10 tails behind
each noreturn UtilAssert 0x780C00 stay dead.
"""
import world

CASE = world.case(0x5ECA90, 456, 'CUIControlButtonCharacterBiographyRevert', 'CUIControlButtonCharacterBiographyRevert::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 525},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 7},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
    'game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
