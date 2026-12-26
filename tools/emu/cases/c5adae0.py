"""0x5ADAE0 CInfGame::SelectToolbar: the button bar for the selected group.

From the listing 0x5adae0..0x5adc86.  State word +0x1b96 to 0 and the chosen
button (+0x35f6) to 100.  Nobody selected: bar 0; several: bar 110; one: bar
114 with his own buttons (+0x3d14) and weapon set (byte +0x4c68) for a player
character, bar 110 with the weapon set for anyone else, bar 0 when he is
missing.  Then an open container panel (8) of the world screen is closed, but
not after the missing one.
"""
import struct

import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::SelectToolbar', 0x5ADAE0, '?SelectToolbar@CInfGame@@QAEXXZ', chitin=True,
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'world': 'CScreenWorld', 'list': None}, size={'list': 0x20},
    fields={'state': ('this', 0x1B96, ('m_nState',), 2), 'button': ('this', 0x35F6, ('m_cButtonArray', 'm_nSelectedButton'), 4),
            'bar': ('this', 0x1C78, ('m_cButtonArray',), 0), 'group': ('this', 0x3884, ('m_group',), 0),
            'array': ('this', 0x372C, ('m_cObjectArray',), 0),
            'count': ('this', 0x3896, ('m_group', 'm_memberList', 'm_nCount'), 4),
            'buttons': ('a', 0x3D14, ('field_3D14',), 0), 'weapon': ('a', 0x4C68, ('m_nWeaponSet',), 1),
            'world-screen': ('chitin', 0x1C88, ('m_pEngineWorld',), 4), 'panel': ('world', 0xEA4, ('field_EA4',), 4)},
    callees=['GetShare', 'ReleaseShare', ('GetGroupList', 'list', 'thiscall', []),
             ('SetState', 'set', 'thiscall', ['u32', 'u8']), ('IsPC', 'pc', 'cdecl', ['addr']),
             ('UpdateCustomizableButtonTypes', 'types', 'thiscall', ['addr']),
             ('UpdateSelectedWeaponSet', 'weapons', 'thiscall', ['u8']),
             ('StopContainer', 'stop', 'thiscall', []), ('delete', 'del', 'cdecl', ['addr'])],
    extra={'list': 0x4060E0, 'list_ours': ('map', '?GetGroupList@CAIGroup@@QAEPAHXZ'),
           'set': 0x589110, 'set_ours': ('map', '?SetState@CInfButtonArray@@QAEHHE@Z'),
           'pc': 0x5851F0, 'pc_ours': ('map', '?IsPC@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
           'types': 0x595E70, 'types_ours': ('map', '?UpdateCustomizableButtonTypes@CInfButtonArray@@QAEXPAH@Z'),
           'weapons': 0x595F70, 'weapons_ours': ('map', '?UpdateSelectedWeaponSet@CInfButtonArray@@QAEXE@Z'),
           'stop': 0x690EB0, 'stop_ours': ('map', '?StopContainer@CScreenWorld@@QAEXXZ'),
           'del': 0x7FC984, 'del_ours': ('map', '??_V@YAXPAX@Z')})
build = accessor.builder(CASE)


def ask(n, pc=1, share=0, panel=8, listed='&list'):
    return {'state': 5, 'button': 7, 'count': n, 'weapon': 3, 'world-screen': '&world', 'panel': panel,
            'list': struct.pack('<8i', 100, 101, *[-1] * 6), 'out': {'GetShare': '&a'},
            'ret': {'GetGroupList': listed, 'IsPC': pc, 'GetShare': share}}


SETS = {
    'nobody': ask(0), 'several': ask(3), 'two-other-panel': ask(2, panel=7), 'one': ask(1), 'one-no-panel': ask(1, panel=0),
    'one-creature': ask(1, pc=0), 'pc-is-one': ask(1, pc=2), 'gone': ask(1, share=1), 'held': ask(1, share=[4, 5, 0]),
    'no-list': ask(1, listed=0), 'byte-count': ask(0x100),
}
