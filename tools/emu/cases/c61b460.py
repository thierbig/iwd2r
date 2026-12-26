"""0x61B460 CUIControlButtonCharGenKnownArcaneSpellSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 35 of the 37
basic blocks of the original.
"""
import world

CASE = world.case(0x61B460, 738, 'CUIControlButtonCharGenKnownArcaneSpellSelection', 'CUIControlButtonCharGenKnownArcaneSpellSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 16},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 1, 'set': {
        'Request#0.ret': 1654,
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 9,
        'this.m_bSelected': 0,
    }},
    'draw-3': {'seed': 1, 'set': {'GetDeny#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
