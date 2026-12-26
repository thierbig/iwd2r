"""0x5EB340 CUIControlButtonCharacterClassSelection::CUIControlButtonCharacterClassSelection, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 20 of the 23
basic blocks of the original.
No set reaches 0x5EB3DC, 0x5EB410.
"""
import world

CASE = world.case(0x5EB340, 434, 'CUIControlButtonCharacterClassSelection', 'CUIControlButtonCharacterClassSelection::CUIControlButtonCharacterClassSelection')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 23},
    'draw-6': {'seed': 25},
    'draw-7': {'seed': 398},
    'draw-8': {'seed': 8, 'set': {'this.m_nID': 5}},
    'draw-9': {'seed': 4, 'set': {'this.m_nID': 9}},
    'draw-10': {'seed': 14},
    'draw-11': {'seed': 0, 'set': {
        'CSound#0.ret': 4294967293,
        'CUIControlButton3State#0.ret': 1,
        'this.m_nID': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
