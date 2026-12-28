"""0x5EF6B0 CUIControlButtonCharacterSoundPlay::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets; the three search draws reach 3 of the 5 basic blocks of the
original.
'pchar-null' plants chitin.m_pEngineCharacter = 0 and drives the
pCharacter-null assert at 0x5EF6C0 (both sides terminate in assert());
the last miss is the dead `add esp,0x10` tail 0x5EF6D5 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5EF6B0, 51, 'CUIControlButtonCharacterSoundPlay', 'CUIControlButtonCharacterSoundPlay::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'pchar-null': {'seed': 1, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
