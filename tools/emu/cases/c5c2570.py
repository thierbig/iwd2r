"""0x5C2570 CInfGame::ReadyCharacterTerminationSequence: the leader has died.

From the listing 0x5c2570..0x5c2624.  Nothing when the dword +0x43d8 is set.
Otherwise mode 0x142 and the cut scene flag, cursor 0, no scrolling in the shown
area (+0x238), 150 ticks to go (+0x4afc) and the two arguments kept in the world
screen (+0x10f0, +0x10f4).
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::ReadyCharacterTerminationSequence', 0x5C2570,
    '?ReadyCharacterTerminationSequence@CInfGame@@QAEXHH@Z', chitin=True,
    objects={'this': 'CInfGame', 'world': 'CScreenWorld', 'a': 'CGameArea', 'b': 'CGameArea', 'cursor': None},
    size={'cursor': 0x100}, args=[('one', 'val'), ('two', 'val')],
    fields={'off': ('this', 0x43D8, ('m_gameSave', 'field_1AC'), 4),
            'mode': ('this', 0x43E2, ('m_gameSave', 'm_mode'), 4),
            'cut-scene': ('this', 0x43E6, ('m_gameSave', 'm_cutScene'), 4),
            'delay': ('this', 0x4AFC, ('m_nCharacterTerminationSequenceDelay',), 4),
            'temp-cursor': ('this', 0x1BA1, ('m_tempCursor',), 1), 'shown': ('this', 0x37E0, ('m_visibleArea',), 1),
            **{'area%d' % i: ('this', 0x37E2 + 4 * i, ('m_gameAreas', 4 * i), 4) for i in range(12)},
            'a-scroll': ('a', 0x238, ('m_nScrollState',), 4), 'b-scroll': ('b', 0x238, ('m_nScrollState',), 4),
            'cursor-object': ('chitin', 0x1C50, ('m_pObjectCursor',), 4),
            'world-screen': ('chitin', 0x1C88, ('m_pEngineWorld',), 4),
            'kept-one': ('world', 0x10F0, ('field_10F0',), 4), 'kept-two': ('world', 0x10F4, ('field_10F4',), 4)},
    callees=[('SetCursor', 'set', 'thiscall', ['u32', 'u8'])],
    extra={'set': 0x5972E0, 'set_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z')})
build = accessor.builder(CASE)
W = {**{'area%d' % i: 0 for i in range(12)}, 'area0': '&a', 'area11': '&b', 'off': 0, 'mode': 5, 'cut-scene': 0,
     'temp-cursor': 9, 'shown': 0, 'a-scroll': 3, 'b-scroll': 3, 'cursor-object': '&cursor',
     'world-screen': '&world', 'one': 16498, 'two': 0x12345}
SETS = {'plain': W, 'last-area': dict(W, shown=11), 'off': dict(W, off=1), 'off-high-bit': dict(W, off=0x10000)}
