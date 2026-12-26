"""0x5BD270 CInfGame::RemoveCharacterFromParty.

From the listing 0x5bd270..0x5bd4d2.  Someone who is not in marching order is
looked for in the overflow array (+0x3864): taken out of it, with `overflow` 1.
A member leaves every slot (+0x3816), the selected group and his statistics;
those behind him move up one place and get their tool tip (one that cannot be
taken moves without it); he goes to the head of the global creatures (+0x3848),
the count goes down, the last portrait is freed and disabled and panel 22/0
redrawn.  One that cannot be taken leaves only his slot.
"""
import struct

import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case(
    'CInfGame::RemoveCharacterFromParty', 0x5BD270, '?RemoveCharacterFromParty@CInfGame@@QAEHHAAH@Z', ret='u32',
    chitin=True, objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite', 'world': 'CScreenWorld',
                          'panel': 'CUIPanel', 'waiting': None}, size={'waiting': 16},
    fields={**engine_rows.PARTY, **engine_rows.portraits(**engine_rows.FIXED),
            'over': ('this', 0x3868, ('m_characterOverflow', 'm_pData'), 4),
            'over-n': ('this', 0x386C, ('m_characterOverflow', 'm_nSize'), 4),
            'group': ('this', 0x3884, ('m_group',), 0), 'stats': ('a', 0x4BB6, ('m_cGameStats',), 0),
            'manager': ('world', 0x30, ('m_cUIManager',), 0),
            'world-screen': ('chitin', 0x1C88, ('m_pEngineWorld',), 4)},
    lists={'creatures': ('this', 0x3848, ('m_lstGlobalCreatures',))},
    vtables={'world': 'vt'}, args=[('id', 'val'), ('overflow', 'dword')],
    callees=['GetDeny', 'ReleaseDeny', ('Remove', 'remove', 'thiscall', ['addr']),
             ('GetNameRef', 'name', 'thiscall', []), ('RecordLeaveParty', 'record', 'thiscall', []),
             ('UpdatePortraitToolTip', 'tip', 'thiscall', ['u32', 'u32']),
             ('SetFootstepChannel', 'foot', 'thiscall', []), ('EnablePortrait', 'enable', 'thiscall', ['u8', 'u32']),
             ('GetPanel_22_0', 'which', 'thiscall', []), ('GetPanel', 'panel', 'thiscall', ['u32']),
             ('InvalidateRect', 'redraw', 'thiscall', ['addr'])],
    extra={'vt': 0x85A250, 'vt_ours': ('map', '??_7CScreenWorld@@6B@'),
           'remove': 0x406210, 'remove_ours': ('map', '?Remove@CAIGroup@@QAEXPAVCGameSprite@@@Z'),
           'record': 0x4CB030, 'record_ours': ('map', '?RecordLeaveParty@CGameStatsSprite@@QAEXXZ'),
           'name': 0x71F820, 'name_ours': ('map', '?GetNameRef@CGameSprite@@QAEIXZ'),
           'tip': 0x5AFE90, 'tip_ours': ('map', '?UpdatePortraitToolTip@CInfGame@@QAEXII@Z'),
           'foot': 0x703270, 'foot_ours': ('map', '?SetFootstepChannel@CGameSprite@@QAEXXZ'),
           'enable': 0x5AFD90, 'enable_ours': ('map', '?EnablePortrait@CInfGame@@QAEXEH@Z'),
           'which': 0x693000, 'which_ours': ('map', '?GetPanel_22_0@CScreenWorld@@QAEIXZ'),
           'panel': 0x4D4000, 'panel_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
           'redraw': 0x4D3810, 'redraw_ours': ('map', '?InvalidateRect@CUIPanel@@QAEXPBVCRect@@@Z')})
_build = accessor.builder(CASE)


def build(side, inp, pe, addrs, ctx):
    m = _build(side, inp, pe, addrs, ctx)

    # the C runtime's block move under the array's RemoveAt, on either side
    def move(_m, a):
        m.uc.mem_write(a[0], bytes(m.uc.mem_read(a[1], a[2])))
        return a[0], None
    m.add_stub({'name': 'memmove', 'kind': 'code' if side == 'orig' else 'iat', 'addr': addrs['move_' + side],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': move})
    return m


CASE['extra'].update({'move_orig': 0x7E84F0, 'move_ours': ('import', 'memmove')})


def ask(ident, party=(1, 2, 3), slots=None, over=(), creatures=(50,), deny=0):
    return {**ids('portrait', *party), **ids('slot', *(party if slots is None else slots)), 'party': len(party),
            'over': '&waiting', 'over-n': len(over), 'waiting': struct.pack('<4i', *(list(over) + [0] * 4)[:4]),
            'creatures': list(creatures), 'world-screen': '&world', 'id': ident, 'overflow': 9,
            'out': {'GetDeny': ['&a'] + ['&b'] * 8},
            'ret': {'GetDeny': deny, 'GetNameRef': 4321, 'GetPanel_22_0': 22, 'GetPanel': '&panel'}}


SETS = {
    'first': ask(1), 'middle': ask(2), 'last': ask(3), 'only': ask(1, (1,)), 'of-six': ask(2, (1, 2, 3, 4, 5, 6)),
    'other-slot-order': ask(1, slots=(3, -1, 1, 2)), 'two-slots': ask(1, slots=(1, 1, 2)),
    'stranger': ask(9), 'nobody': ask(-1), 'no-creatures': ask(3, creatures=()),
    'waiting-first': ask(7, over=(7, 8)), 'waiting-last': ask(8, over=(6, 7, 8)), 'waiting-gone': ask(7, over=(7, 8), deny=1),
    'waiting-held': ask(7, over=(6, 7, 8), deny=[4, 0]), 'gone': ask(1, deny=1), 'held': ask(3, deny=[5, 4, 0]),
    'next-gone': ask(1, deny=[0, 1, 0]), 'next-held': ask(1, deny=[0, 4, 0, 0]),
}
