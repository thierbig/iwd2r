"""0x5EEDA0 CUIControlButtonCharacterCustomizeMenu::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets; the six search draws reach 11 of the 13 basic blocks of the
original.
'pchar-null' plants chitin.m_pEngineCharacter = 0 and drives the
pCharacter-null assert at 0x5EEDB3 (both sides terminate in assert());
the last miss is the dead `add esp,0x10` tail 0x5EEDC8 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5EEDA0, 114, 'CUIControlButtonCharacterCustomizeMenu', 'CUIControlButtonCharacterCustomizeMenu::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 7},
    'pchar-null': {'seed': 1, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
