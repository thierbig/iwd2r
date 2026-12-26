"""0x5BDB70 CInfGame::GetScrollSpeed: how fast the view moves.

From the listing 0x5bdb70..0x5bdb96: the keyboard's speed (options +0x443e)
while the shown area (byte +0x37e0 into +0x37e2) scrolls by key (+0x23c), else
the mouse's (+0x43f2).
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetScrollSpeed', 0x5BDB70, '?GetScrollSpeed@CInfGame@@QAEIXZ', ret='u32',
    objects={'this': 'CInfGame', 'a': 'CGameArea', 'b': 'CGameArea'},
    fields={**{'area%d' % i: ('this', 0x37E2 + 4 * i, ('m_gameAreas', 4 * i), 4) for i in range(12)},
            'shown': ('this', 0x37E0, ('m_visibleArea',), 1),
            'keyboard': ('this', 0x443E, ('m_cOptions', 'm_nKeyboardScrollSpeed'), 4),
            'mouse': ('this', 0x43F2, ('m_cOptions', 'm_nMouseScrollSpeed'), 4),
            'a-key': ('a', 0x23C, ('m_nKeyScrollState',), 4), 'b-key': ('b', 0x23C, ('m_nKeyScrollState',), 4)})
build = accessor.builder(CASE)
W = {**{'area%d' % i: 0 for i in range(12)}, 'area0': '&a', 'area11': '&b', 'keyboard': 36, 'mouse': 30}
SETS = {
    'mouse': dict(W, shown=0, **{'a-key': 0, 'b-key': 1}),
    'keyboard': dict(W, shown=0, **{'a-key': 1, 'b-key': 0}),
    'keyboard-high-bit': dict(W, shown=11, **{'a-key': 0, 'b-key': 0x100}),
    'mouse-last-area': dict(W, shown=11, **{'a-key': 1, 'b-key': 0}),
}
