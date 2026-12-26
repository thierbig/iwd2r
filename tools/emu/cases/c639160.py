"""0x639160 CScreenKeymaps::HandleKeyDown, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 72 of the 121
basic blocks of the original.
No set reaches the assertion at 0x6391F5. No set reaches 0x6391DC, 0x63920D,
0x63922C, 0x639318, 0x639322, 0x63938B, 0x6393D9, 0x6393E2, 0x639407, 0x639425,
0x639473, 0x639495 (CBaldurEngine::FetchString), 0x6394A4, 0x6394B6 and 33
further blocks.
"""
import world

CASE = world.case(0x639160, 1415, 'CScreenKeymaps', 'CScreenKeymaps::HandleKeyDown', real=('CInfGame::sub_5A97D0', 'CInfGame::sub_5A9780'))

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'arg0': 89,
        'this.m_nPage': 3,
        'this.m_nSelectedKeymapIndex': 5,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-1': {'seed': 3, 'set': {
        'arg0': 89,
        'this.m_nPage': 3,
        'this.m_nSelectedKeymapIndex': 5,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-2': {'seed': 13, 'set': {'arg0': 13, 'this.m_nPage': 3, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-3': {'seed': 24, 'set': {'arg0': 39, 'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 5}},
    'draw-4': {'seed': 8, 'set': {
        'arg0': 27,
        'this.m_nPage': 0,
        'this.m_nSelectedKeymapIndex': 5,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-5': {'seed': 8, 'set': {'arg0': 27, 'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 5}},
    'draw-6': {'seed': 0, 'set': {
        'arg0': 44,
        'this.m_nPage': 1,
        'this.m_nSelectedKeymapIndex': -1,
        'OnKeyDown#0.ret': 0,
    }},
    'draw-7': {'seed': 24, 'set': {'arg0': 13, 'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 5}},
    'draw-8': {'seed': 6, 'set': {'arg0': 46, 'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-9': {'seed': 7, 'set': {'arg0': 13, 'this.m_nPage': 3, 'this.m_nSelectedKeymapIndex': 5}},
    'draw-10': {'seed': 19, 'set': {'arg0': 57, 'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 0}},
    'draw-11': {'seed': 22, 'set': {'arg0': 9, 'this.m_nPage': 1, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-12': {'seed': 3, 'set': {
        'arg0': 78,
        'this.m_nPage': 3,
        'this.m_nSelectedKeymapIndex': 5,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-13': {'seed': 27, 'set': {'arg0': 90, 'this.m_nPage': 1, 'this.m_nSelectedKeymapIndex': 0}},
    'draw-14': {'seed': 34, 'set': {'arg0': 65, 'this.m_nPage': 3, 'this.m_nSelectedKeymapIndex': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
