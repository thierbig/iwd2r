"""0x5EA9F0 CUIControlButtonCharacter5EA900::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original.
'engine-null' plants chitin.m_pEngineCharacter = 0 and drives the
pCharacter-null assert at 0x5EAA00 (both sides terminate in assert());
the last miss is the dead `add esp,0x10` tail 0x5EAA15 behind the
noreturn UtilAssert.
"""
import world

CASE = world.case(0x5EA9F0, 51, 'CUIControlButtonCharacter5EA900', 'CUIControlButtonCharacter5EA900::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'engine-null': {'seed': 1, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
