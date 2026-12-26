"""0x5CA1B0 CSpellList::Load: keeps a copy of a list of spells.

From the listing 0x5ca1b0..0x5ca246.  An empty vector changes nothing.
Otherwise a new array of `size` entries of 8 bytes at +0 and the count at +4; no
memory is an assertion.  The vector's first and last pointer are at +4 and +8 in
the exe's library, at +0 and +4 in ours.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CSpellList::Load', 0x5CA1B0,
    '?Load@CSpellList@@QAEXABV?$vector@VCSpellListEntry@@V?$allocator@VCSpellListEntry@@@std@@@std@@@Z',
    objects={'this': 'CSpellList', 'spells': None, 'entries': None, 'made': None},
    size={'this': 0x10, 'spells': 0x10, 'entries': 0x40, 'made': 0x40},
    fields={'list': ('this', 0, ('m_pList',), 4), 'count': ('this', 4, ('m_nCount',), 4),
            'first': ('spells', 4, (0,), 4), 'last': ('spells', 8, (4,), 4),
            **{'%s%d' % (o, i): (o, 4 * i, (), 4) for o in ('entries', 'made') for i in range(8)}},
    lib=('mem_ours',), args=[('spells-at', 'val')], callees=['UtilAssert', ('new', 'new', 'cdecl', ['u32'])],
    extra={'new': 0x7FC95B, 'new_ours': ('map', '??2@YAPAXI@Z')})
build = accessor.builder(CASE)


def ask(n, first='@entries0', made='&made'):
    return {'list': 0x99, 'count': 0x98, 'first': first, 'last': '@entries%d' % (2 * n) if first else 0, 'spells-at': '&spells', 'ret': {'new': made},
            **{'entries%d' % i: 0x1111 * (i + 1) for i in range(8)}, **{'made%d' % i: 0x5A5A5A5A for i in range(8)}}


SETS = {'one': ask(1), 'three': ask(3), 'empty': ask(0), 'nothing': ask(0, 0), 'no-memory': ask(2, made=0)}
