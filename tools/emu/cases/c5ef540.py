"""0x5EF540 CUIControlButtonCharacterSoundPlay::CUIControlButtonCharacterSoundPlay, in a made-up world (tools/emu/world.py).

4 sets; they reach 7 of the 8 basic blocks of the original.
The last miss is the dead `add esp,0x10` tail 0x5EF5AB behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5EF540, 175, 'CUIControlButtonCharacterSoundPlay', 'CUIControlButtonCharacterSoundPlay::CUIControlButtonCharacterSoundPlay')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # m_pEngineCharacter null -> assert 0x5EF595 (line 15391 = 0x3c1f),
    # EQUAL(assert).
    'engine-null': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
