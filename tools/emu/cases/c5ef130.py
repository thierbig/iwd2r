"""0x5EF130 CUIControlButtonCharacterAppearanceRight::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 34
basic blocks of the original.
'chitin-null' plants m_pEngineCharacter = 0 and fires the line-15273
assertion body 0x5ef16b.  The two misses are dead tails behind the
noreturn UtilAssert 0x780c00: the add esp,0x10 after the
pGame/pCharacter assert, and 0x5ef228 after the default-arm assert
0x5ef223 (line 0x710 = 1808; the tail pops and returns, which
UtilAssert never lets happen).
"""
import world

CASE = world.case(0x5EF130, 563, 'CUIControlButtonCharacterAppearanceRight', 'CUIControlButtonCharacterAppearanceRight::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nGender': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 19},
    'draw-3': {'seed': 0, 'set': {'GetDeny#0.ret': 5}},
    'draw-4': {'seed': 20},
    'chitin-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
