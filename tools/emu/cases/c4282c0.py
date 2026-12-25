"""0x4282C0 CBaldurEngine::OnLeftPanelButtonClick.

The buttons of the left panel, from the listing 0x4282c0..0x4285d6 and its jump
table: 0 world, 4 spellbook, 5 inventory (UnPauseGame at the end), 6 journal (its
chapter +0x442 is the game's, held to 0..NUM_CHAPTERS-1), 7 map, 8 character, 9
options (+0xE92 cleared), 13 the single-player screen (+0x45C = 2, then
StartSinglePlayer(2)).  All but 0 and 13 first hand the active screen's
selected character to the new one.  A button of the open screen does nothing.

Every object has CBaldurEngine's real vtable, so the calls are dispatched, and
each compared call names its screen: this case shows which screen a button opens.

Left out: button 13 with a network provider opens the multiplayer screen in the
exe (0x42859e); ours has no such screen (docs/evidence/4282C0.md).
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::OnLeftPanelButtonClick',
    'short': 'OnLeftPanelButtonClick',
    'exe': 0x4282C0,
    'ours': ('map', '?OnLeftPanelButtonClick@CBaldurEngine@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': None, 'baldur': 'CBaldurChitin', 'game': None, 'other': None,
                'world': None, 'spellbook': None, 'inventory': None, 'journal': 'CScreenJournal',
                'map': None, 'character': None, 'options': 'CScreenOptions',
                'single': 'CScreenSinglePlayer'},
    'size': {'this': 0x10, 'game': 0x10, 'other': 0x10, 'world': 0x10, 'spellbook': 0x10,
             'inventory': 0x10, 'journal': 0x600, 'map': 0x10, 'character': 0x10,
             'options': 0x1000, 'single': 0x600},
    'globals': {'gchitin': 'baldur', 'gbaldur': 'baldur'},
    'vtables': dict.fromkeys(('other', 'world', 'spellbook', 'inventory', 'journal', 'map',
                              'character', 'options', 'single'), 'vt'),
    'fields': {
        'active': ('baldur', 0x3C4, ('pActiveEngine',), 4),
        'provider': ('baldur', 0x96E, ('cNetwork', 'm_nServiceProvider'), 4),
        'pgame': ('baldur', 0x1C54, ('m_pObjectGame',), 4),
        'pworld': ('baldur', 0x1C88, ('m_pEngineWorld',), 4),
        'pspellbook': ('baldur', 0x1C80, ('m_pEngineSpellbook',), 4),
        'pinventory': ('baldur', 0x1C68, ('m_pEngineInventory',), 4),
        'pjournal': ('baldur', 0x1C6C, ('m_pEngineJournal',), 4),
        'pmap': ('baldur', 0x1C74, ('m_pEngineMap',), 4),
        'pcharacter': ('baldur', 0x1C60, ('m_pEngineCharacter',), 4),
        'poptions': ('baldur', 0x1C78, ('m_pEngineOptions',), 4),
        'psingle': ('baldur', 0x1C94, ('m_pEngineSinglePlayer',), 4),
        'chapter': ('journal', 0x442, ('m_nChapter',), 4),
        'from-main-menu': ('options', 0xE92, ('m_bFromMainMenu',), 1),
        'mode': ('single', 0x45C, ('field_45C',), 4),
    },
    'args': [('button', 'val')],
    'callees': [
        ('SelectEngine', 'select', 'thiscall', ['addr']),
        ('GetSelectedCharacter', 'selected', 'thiscall', []),
        ('OnPortraitLClick', 'portrait', 'thiscall', ['u32']),
        ('CInfGame::GetCurrentChapter', 'current', 'thiscall', []),
        ('CScreenInventory::UnPauseGame', 'unpause', 'thiscall', []),
        ('CScreenSinglePlayer::StartSinglePlayer', 'start', 'thiscall', ['u32']),
    ],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt': 0x8480EC,
        'vt_ours': ('map', '??_7CBaldurEngine@@6B@'),
        'select': 0x427990,
        'select_ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z'),
        'selected': 0x427930,
        'selected_ours': ('map', '?GetSelectedCharacter@CBaldurEngine@@UAEHXZ'),
        'portrait': 0x427A60,
        'portrait_ours': ('map', '?OnPortraitLClick@CBaldurEngine@@UAEXI@Z'),
        'current': 0x428620,
        'current_ours': ('map', '?GetCurrentChapter@CInfGame@@QAEHXZ'),
        'unpause': 0x62CAA0,
        'unpause_ours': ('map', '?UnPauseGame@CScreenInventory@@QAEXXZ'),
        'start': 0x663C90,
        'start_ours': ('map', '?StartSinglePlayer@CScreenSinglePlayer@@QAEXH@Z'),
    },
}
build = accessor.builder(CASE)

SCREENS = {0: 'world', 4: 'spellbook', 5: 'inventory', 6: 'journal', 7: 'map', 8: 'character',
           9: 'options', 13: 'single'}


def ask(button, active='other', chapter=3):
    out = {'p' + s: '&' + s for s in SCREENS.values()}
    return dict(out, button=button, active='&' + active, provider=0, pgame='&game',
                chapter=0x55, mode=0x66,
                ret={'GetSelectedCharacter': 4, 'CInfGame::GetCurrentChapter': chapter},
                **{'from-main-menu': 1})


SETS = {
    **{'button %d' % n: ask(n) for n in (*range(15), 20, -1)},
    **{'%s is open' % s: ask(n, s) for n, s in SCREENS.items()},
    **{'chapter %d' % n: ask(6, chapter=n) for n in (-2, 0, 5, 6, 7, 40)},
}
