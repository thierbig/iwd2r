"""0x5ED290 CUIControlEditCharacter::OnKeyDown, in a made-up world (tools/emu/world.py).

5 sets; the four search draws reach 15 of the 17 basic blocks of the
original.
'pchar-null' plants chitin.m_pEngineCharacter = 0 and drives the
pCharacter-null assert at 0x5ED2AF (both sides terminate in assert());
the last miss is the dead `add esp,0x10` tail 0x5ED2C4 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x5ED290, 241, 'CUIControlEditCharacter', 'CUIControlEditCharacter::OnKeyDown')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 8, 'set': {
        'OnKeyDown#0.ret': 0,
        'chitin.m_pEngineCharacter.m_nSelectedCharacter': 1,
        'this.m_pPanel.m_nID': 14123,
    }},
    'draw-3': {'seed': 8, 'set': {'OnKeyDown#0.ret': 3}},
    'pchar-null': {'seed': 1, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
