"""0x464200 CGameAIBase::TakeItemListParty, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 99 of the 126
basic blocks of the original.
"""
import world

CASE = world.case(0x464200, 1866, 'CGameAIBase', 'CGameAIBase::TakeItemListParty', range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6), 'FindItemPersonal#\\d+\\.ret$': (4294967295, 11, 15, 18, 20, 41)})

SETS = {
    'draw-0': {'seed': 471, 'set': {'Load#0.rows.count': 1, 'GetShare#0.ret': 3435973637}},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 6, 'set': {'Load#0.rows.count': 1, 'this.m_curAction.m_actionID': 226}},
    'draw-3': {'seed': 6, 'set': {
        'Load#0.rows.count': 1,
        'this.m_curAction.m_actionID': 226,
        'GetShare#0.ret': 3435973633,
    }},
    'draw-4': {'seed': 6, 'set': {'Load#0.rows.count': 1, 'chitin.m_pObjectGame.m_nCharacters': 0}},
    'draw-5': {'seed': 22},
    'draw-6': {'seed': 5, 'set': {'FindKey#0.ret': 226}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
