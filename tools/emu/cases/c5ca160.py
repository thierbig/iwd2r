"""0x5CA160 CSpellResRefList::Find: a spell's number in the master list.

From the listing 0x5ca160..0x5ca1ac: true and the index of the first entry
whose eight name bytes are equal, false and 0 without one.
"""
import accessor
import engine_rows

NAMES = ('SPWI101', 'SPPR101', 'SPWI102', 'SPWI1011', 'SPWI101')
CASE = engine_rows.case(
    'CSpellResRefList::Find', 0x5CA160, '?Find@CSpellResRefList@@QAE_NABVCResRef@@AAI@Z', ret='u8',
    objects={'this': 'CSpellResRefList', 'names': None, 'asked': None},
    size={'this': 0x10, 'names': 40, 'asked': 8},
    fields={'list': ('this', 0, ('m_pList',), 4), 'count': ('this', 4, ('m_nCount',), 4)},
    args=[('name', 'val'), ('number', 'dword')])
build = accessor.builder(CASE)


def ask(name, count=5, have='&names'):
    pad = lambda s: s.encode().ljust(8, b'\0')
    return {'list': have, 'count': count, 'names': b''.join(map(pad, NAMES)), 'asked': pad(name),
            'name': '&asked', 'number': 88}


SETS = {
    'first-of-two': ask('SPWI101'), 'second': ask('SPPR101'), 'eight-letters': ask('SPWI1011'),
    'absent': ask('SPWI103'), 'small-letters': ask('spwi101'), 'past-the-count': ask('SPWI1011', 3),
    'empty-list': ask('SPWI101', 0, 0), 'no-name': ask(''),
}
