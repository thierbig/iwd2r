"""0x5ED290 CUIControlEditCharacter::OnKeyDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 17
basic blocks of the original.
No set reaches the assertion at 0x5ED2AF.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
