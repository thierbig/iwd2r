"""0x722820 CGameSprite::sub_722820, in a made-up world (tools/emu/world.py).

16 sets, found by the search in that module; they reach 84 of the 99
basic blocks of the original.
"""
import world

CASE = world.case(0x722820, 1296, 'CGameSprite', 'CGameSprite::sub_722820', clean=True)

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_startTypeAI.m_nRace': 1,
        'this.m_startTypeAI.m_nSubRace': 0,
        'Load#0.rows.count': 1,
        'Load#0.cols.count': 2,
        'Load#0.cells[1]': b'1',
        'this.m_innateSpells.m_List.items[0].m_nID': 7,
    }},
    'draw-1': {'seed': 8, 'set': {'this.m_startTypeAI.m_nRace': 2}},
    'draw-2': {'seed': 17},
    'draw-3': {'seed': 23, 'set': {'this.m_startTypeAI.m_nRace': 5}},
    'draw-4': {'seed': 32, 'set': {
        'this.m_startTypeAI.m_nRace': 1,
        'Load#0.rows.count': 1,
        'Load#0.cols.count': 2,
        'Load#0.cells[1]': b'2',
    }},
    'draw-5': {'seed': 26, 'set': {'this.m_startTypeAI.m_nRace': 6, 'this.m_startTypeAI.m_nSubRace': 1}},
    'draw-6': {'seed': 11, 'set': {'this.m_startTypeAI.m_nRace': 3, 'this.m_startTypeAI.m_nSubRace': 1}},
    'draw-7': {'seed': 31, 'set': {'this.m_startTypeAI.m_nRace': 7}},
    'draw-8': {'seed': 1, 'set': {'this.m_startTypeAI.m_nRace': 1, 'this.m_startTypeAI.m_nSubRace': 1}},
    'draw-9': {'seed': 18, 'set': {'this.m_startTypeAI.m_nRace': 4}},
    'draw-10': {'seed': 27, 'set': {'this.m_startTypeAI.m_nSubRace': 2}},
    'draw-11': {'seed': 35},
    'draw-12': {'seed': 0, 'set': {
        'this.m_startTypeAI.m_nRace': 1,
        'this.m_startTypeAI.m_nSubRace': 0,
        'Load#0.rows.count': 2,
        'Load#0.cols.count': 2,
        'Load#0.cells[1]': b'1',
        'Load#0.cells[3]': b'1',
    }},
    'draw-13': {'seed': 2, 'set': {
        'this.m_startTypeAI.m_nRace': 1,
        'this.m_startTypeAI.m_nSubRace': 0,
        'Load#0.rows.count': 1,
        'Load#0.cols.count': 2,
        'Find#0.ret': 1,
        'Find#0.out1': 5,
        'Find#1.out1': 5,
        'Find#1.ret': 1,
        'this.m_innateSpells.m_List.count': 2,
        'Load#0.cells[0]': b'SPIN101',
        'Load#0.cells[1]': b'1',
        'this.m_innateSpells.m_List.items[0].m_nID': 7,
        'this.m_innateSpells.m_List.items[1].m_nID': 8,
    }},
    'draw-14': {'seed': 3, 'set': {
        'this.m_startTypeAI.m_nRace': 1,
        'this.m_startTypeAI.m_nSubRace': 0,
        'Load#0.rows.count': 1,
        'Load#0.cols.count': 2,
        'Find#0.ret': 1,
        'Find#0.out1': 5,
        'Find#1.out1': 5,
        'Find#1.ret': 1,
        'this.m_innateSpells.m_List.count': 0,
        'Load#0.cells[0]': b'SPIN101',
        'Load#0.cells[1]': b'1',
    }},
    # width 0: both inlined GetAt(CPoint) calls fall out of bounds and return
    # m_default "" (exe 722b05/722b75 lea [esp+0x4c]); ours runs its real
    # GetAt(CPoint) bounds arm (src/C2DArray.cpp:324) -> same "" -> atol("")=0
    # -> zero AddSpecialAbility calls.
    'draw-15': {'seed': 4, 'set': {
        'this.m_startTypeAI.m_nRace': 1,
        'this.m_startTypeAI.m_nSubRace': 0,
        'Load#0.rows.count': 1,
        'Load#0.cols.count': 0,
    }},
    # Find#0.out1 matches a known m_List entry -> bKnown=TRUE breaks the scan
    # (exe 722bcc je 722bfc) and AddSpecialAbility is skipped.
    'draw-16': {'seed': 5, 'set': {
        'this.m_startTypeAI.m_nRace': 1,
        'this.m_startTypeAI.m_nSubRace': 0,
        'Load#0.rows.count': 1,
        'Load#0.cols.count': 2,
        'Find#0.ret': 1,
        'Find#0.out1': 7,
        'this.m_innateSpells.m_List.count': 2,
        'Load#0.cells[0]': b'SPIN101',
        'Load#0.cells[1]': b'1',
        'this.m_innateSpells.m_List.items[0].m_nID': 7,
        'this.m_innateSpells.m_List.items[1].m_nID': 8,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
