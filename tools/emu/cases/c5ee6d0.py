"""0x5EE6D0 CUIControlScrollBarCharacterHatedRace::InvalidateItems, in a made-up world (tools/emu/world.py).

5 sets; the four search draws reach 17 of the 19 basic blocks of the
original.
'pchar-null' plants chitin.m_pEngineCharacter = 0 and drives the
pCharacter-null assert at 0x5EE6FC (both sides terminate in assert());
the last miss is the dead `add esp,0x10` tail 0x5EE711 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5EE6D0, 322, 'CUIControlScrollBarCharacterHatedRace', 'CUIControlScrollBarCharacterHatedRace::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'pchar-null': {'seed': 1, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
