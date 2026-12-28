"""0x5EEEF0 CUIControlButtonCharacterAppearanceLeft::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 34
basic blocks of the original.
'chitin-null' plants m_pEngineCharacter = 0 and fires the line-15211
assertion body 0x5eef2b.  The two misses are dead tails behind the
noreturn UtilAssert 0x780c00: 0x5eef40 (add esp,0x10 after the
pGame/pCharacter assert) and 0x5eefe8 (the tail after the
default-arm assert 0x5eefe3, reached via draw-1; the tail pops and
returns, which UtilAssert never lets happen).
"""
import world

CASE = world.case(0x5EEEF0, 567, 'CUIControlButtonCharacterAppearanceLeft', 'CUIControlButtonCharacterAppearanceLeft::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nGender': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 19},
    'draw-3': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nSelectedCharacter': 2, 'GetDeny#0.ret': 4}},
    'draw-4': {'seed': 20},
    'chitin-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
