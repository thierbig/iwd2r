"""0x5C24F0 CInfGame::StartCharacterTerminationSequence: the "game over" panel.

From the listing 0x5c24f0..0x5c2568.  Mode 0x142 (the game's +0x43e2) becomes
-1, the cut scene flag (+0x43e6) 0; another screen gives way to the world
screen (virtual SelectEngine, +0x2c), which is told to show the panel
(+0x10ec = 1).
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::StartCharacterTerminationSequence', 0x5C24F0,
    '?StartCharacterTerminationSequence@CInfGame@@SAXXZ', chitin=True,
    objects={'this': 'CInfGame', 'world': 'CScreenWorld', 'other': 'CScreenWorld'},
    fields={'mode': ('this', 0x43E2, ('m_gameSave', 'm_mode'), 4),
            'cut-scene': ('this', 0x43E6, ('m_gameSave', 'm_cutScene'), 4),
            'active': ('chitin', 0x3C4, ('pActiveEngine',), 4),
            'world-screen': ('chitin', 0x1C88, ('m_pEngineWorld',), 4),
            'panel': ('world', 0x10EC, ('m_bGameOverPanel',), 4)},
    vtables={'world': 'vt', 'other': 'vt'},
    callees=[('SelectEngine', 'select', 'thiscall', ['addr'])],
    extra={'vt': 0x85A250, 'vt_ours': ('map', '??_7CScreenWorld@@6B@'),
           'select': 0x427990, 'select_ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z')})
build = accessor.builder(CASE)
SETS = {'%s-mode-%#x' % (who, mode & 0xFFFFFFFF): {'mode': mode, 'cut-scene': 1, 'active': '&' + who,
                                                  'world-screen': '&world', 'panel': 0}
        for who in ('world', 'other') for mode in (0x142, 0x141, 0, -1, 0x10142)}
