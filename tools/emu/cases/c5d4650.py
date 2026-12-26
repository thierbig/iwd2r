"""0x5D4650 CScreenChapter::StartText, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 23
basic blocks of the original.
No set reaches the assertion at 0x5D466A.
"""
import world

CASE = world.case(0x5D4650, 333, 'CScreenChapter', 'CScreenChapter::StartText')

SETS = {
    'draw-0': {'seed': 299, 'set': {'this.m_pTextList': 0, 'chitin.m_pObjectGame.m_nCharacters': 0}},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'this.m_pTextList': 0}},
    'draw-3': {'seed': 299, 'set': {
        'this.m_pTextList': 0,
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'GetChapterText#0.ret': 0,
    }},
    'draw-4': {'seed': 299, 'set': {
        'this.m_pTextList': 0,
        'GetShare#0.ret': 5,
        'chitin.m_pObjectGame.m_nCharacters': 0,
    }},
    'draw-5': {'seed': 299, 'set': {
        'this.m_pTextList': 0,
        'GetShare#0.ret': 5,
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'GetChapterText#0.ret.0xc': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
