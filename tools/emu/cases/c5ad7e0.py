"""0x5AD7E0 CInfGame::UnselectAll: every selected character is deselected.

From the listing 0x5ad7e0..0x5ad896.  For each id of the group: takes the
sprite (again while it is held by others, answers 4 and 5), Unselect, lets it
go and has the character's portrait redrawn, by its place in the MARCHING order
(`m_characterPortraits`, +0x382e; -1 for an id that is not in the party).  The
id list is freed at the end.
"""
import struct

import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case(
    'CInfGame::UnselectAll', 0x5AD7E0, '?UnselectAll@CInfGame@@QAEXXZ',
    objects={'this': 'CInfGame', 'sprite': 'CGameSprite', 'other': 'CGameSprite', 'list': None},
    size={'list': 0x20},
    fields={**engine_rows.portraits(), **engine_rows.portraits(**engine_rows.FIXED),
            'group': ('this', 0x3884, ('m_group',), 0), 'array': ('this', 0x372C, ('m_cObjectArray',), 0),
            'count': ('this', 0x3896, ('m_group', 'm_memberList', 'm_nCount'), 4)},
    callees=['GetDeny', 'ReleaseDeny', ('GetGroupList', 'list', 'thiscall', []),
             ('Unselect', 'unselect', 'thiscall', []),
             ('UpdatePortrait', 'portrait', 'thiscall', ['u16', 'u32']),
             ('delete', 'del', 'cdecl', ['addr'])],
    extra={'list': 0x4060E0, 'list_ours': ('map', '?GetGroupList@CAIGroup@@QAEPAHXZ'),
           'unselect': 0x7060C0, 'unselect_ours': ('map', '?Unselect@CGameSprite@@QAEXXZ'),
           'portrait': 0x5AF360, 'portrait_ours': ('map', '?UpdatePortrait@CInfGame@@QAEXFI@Z'),
           'del': 0x7FC984, 'del_ours': ('map', '??_V@YAXPAX@Z')})
build = accessor.builder(CASE)


def ask(group, deny=0, order=(100, 101, 102), fixed=(100, 101, 102)):
    return {**ids('portrait', *order), **ids('slot', *fixed), 'count': len(group),
            'list': struct.pack('<8i', *(group + [-1] * 8)[:8]),
            'ret': {'GetGroupList': '&list', 'GetDeny': deny},
            'out': {'GetDeny': '&sprite'}}


SETS = {
    'nobody': ask([]),
    'one': ask([101]),
    'all': ask([100, 101, 102]),
    # the player has moved the characters: the marching order differs from the slots
    'reordered': ask([100, 101, 102], order=(102, 100, 101)),
    'reordered-one': ask([102], order=(102, 100, 101)),
    'gap-in-slots': ask([102], order=(100, 102), fixed=(100, -1, 102)),
    'not-in-party': ask([500]),
    'no-id': ask([-1]),
    'held': ask([100, 101], deny=[4, 5, 0, 0]),
    'gone': ask([100, 101], deny=[2, 0]),
    'all-gone': ask([100, 101], deny=1),
}
