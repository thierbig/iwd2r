"""0x5EBA50 CUIControlButtonInformationDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets; they reach 4 of the 5 basic blocks of the original.
The last miss is the dead `add esp,0x10` tail 0x5EBA75 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5EBA50, 51, 'CUIControlButtonInformationDone', 'CUIControlButtonInformationDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # m_pEngineCharacter null -> assert 0x5EBA60 (line 12874 = 0x324a),
    # EQUAL(assert).
    'engine-null': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
