"""0x5CA250 CSpellList::GetSpellLevel: is the spell in this list, and where.

From the listing 0x5ca250..0x5ca290.  Walks the entries {id, level} and
answers true at the entry whose id is `nID`.  The second argument gets the
index of the entry BEFORE the match (0 for the first): it is written after
each miss, and set to 0 again when nothing matches.  The one caller
(CGameEffectLearnSpell::ApplyEffect, 0x4bcaa5) uses it as an index into the
same list (0x4bcade..0x4bcb24).
"""
import struct

import accessor
import engine_rows

CASE = engine_rows.case(
    'CSpellList::GetSpellLevel', 0x5CA250, '?GetSpellLevel@CSpellList@@QAE_NABIAAI@Z', ret='u8',
    objects={'this': 'CSpellList', 'entries': None}, size={'this': 0x10, 'entries': 8 * 9},
    fields={'list': ('this', 0, ('m_pList',), 4), 'count': ('this', 4, ('m_nCount',), 4)},
    args=[('id', 'dword'), ('answer', 'dword')])
build = accessor.builder(CASE)


def nine(level, *ids):
    """The nine entries of a level: every one carries the level itself."""
    return b''.join(struct.pack('<2I', i, level) for i in ids).ljust(72, b'\0')


NINTH = nine(9, 300, 301, 302, 303, 304, 305, 306, 307, 308)     # as many as LISTSPLL has
SETS = {name: {'list': '&entries', 'count': count, 'entries': NINTH, 'id': ident, 'answer': 77}
        for name, count, ident in (
            ('first', 9, 300), ('second', 9, 301), ('middle', 9, 304), ('last', 9, 308),
            ('absent', 9, 299), ('past-the-count', 5, 306), ('empty', 0, 300), ('one', 1, 300))}
SETS['low-level'] = dict(SETS['middle'], entries=nine(1, 5, 6, 7, 8, 9), count=5, id=9)
SETS['no-list'] = dict(SETS['empty'], list=0)
