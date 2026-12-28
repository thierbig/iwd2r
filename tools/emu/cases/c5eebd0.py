"""0x5EEBD0 CUIControlButtonCharacterCustomizeMenu::CUIControlButtonCharacterCustomizeMenu, in a made-up world (tools/emu/world.py).

8 sets; they reach 14 of the 15 basic blocks of the original.
The last miss is the dead `add esp,0x10` tail 0x5EEC3B behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5EEBD0, 225, 'CUIControlButtonCharacterCustomizeMenu', 'CUIControlButtonCharacterCustomizeMenu::CUIControlButtonCharacterCustomizeMenu')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 23},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 4},
    # m_pEngineCharacter null -> assert 0x5EEC25 (line 15039 = 0x3abf),
    # EQUAL(assert).
    'engine-null': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
