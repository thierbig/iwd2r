"""0x61F9E0 CUIControlScrollBarCharGenHatedRace::OnPageDown, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 15 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x61F9E0, 254, 'CUIControlScrollBarCharGenHatedRace', 'CUIControlScrollBarCharGenHatedRace::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 13},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
    'engine-null': {'seed': 0, 'set': {
        'chitin.m_pEngineCreateChar': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': 0,
        'chitin.m_pObjectGame': 0,
    }},
    'clamp-assert': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
