"""0x5CAC30 CInfGame::GetSpellLevel: the level at which a class or deity has a spell.

From the listing 0x5cac30..0x5cadde.  The spell's number comes from the master
list (+0x4bf8, +0x4bfc).  With a specialization the deity's lists are searched
(+0x4e2c + 76 per deity), else the class's (+0x4c18 + 76 per class): nine lists
of {id, level} pairs, the answer is the list's index 0..8 and 9 for a spell the
class does not have.  A spell that is not in the master list asserts.

The exe walks the fixed nine levels (0x5cad28/0x5cad64 cmp edi,0x9) and never
reads the group's m_nHighestLevel (+0x48); each level carries the InfGame.h:772
assert.  Ours once bounded the walk by m_nHighestLevel and returned 9 for an
entry past it — set 'past-highest' decides (exe 5, ours was 9).
"""
import struct

import accessor
import engine_rows

GROUPS = {'wizard': ('m_spellsByClass', 0x4C18, 6), 'cleric': ('m_spellsByClass', 0x4C18, 1),
          'bard': ('m_spellsByClass', 0x4C18, 0), 'oghma': ('m_spellsByDomain', 0x4E2C, 4)}
CASE = engine_rows.case(
    'CInfGame::GetSpellLevel', 0x5CAC30, '?GetSpellLevel@CInfGame@@QAEHABVCResRef@@EI@Z', ret='u32',
    chitin=True, lib=('cstring',), extra={'empty_orig': 0x8C1758},
    objects={'this': 'CInfGame', 'names': None, 'asked': None, 'low': None, 'high': None},
    size={'names': 40, 'asked': 8, 'low': 16, 'high': 16},
    fields={'list': ('this', 0x4BF8, ('m_spells', 'm_pList'), 4),
            'count': ('this', 0x4BFC, ('m_spells', 'm_nCount'), 4),
            **{'%s-%d-%s' % (g, n, what): ('this', at + 76 * i + 8 * n + 4 * k, (member, 76 * i + 8 * n + 4 * k), 4)
               for g, (member, at, i) in GROUPS.items() for n in range(9) for k, what in enumerate(('list', 'n'))},
            **{g + '-highest': ('this', at + 76 * i + 72, (member, 76 * i + 72), 4)
               for g, (member, at, i) in GROUPS.items()}},
    args=[('name', 'val'), ('class', 'val'), ('specialization', 'val')], callees=['UtilAssert'])
build = accessor.builder(CASE)
pad = lambda s: s.encode().ljust(8, b'\0')


def ask(name, cls, spec=0, highest=9, **lists):
    out = {'list': '&names', 'count': 5, 'names': b''.join(map(pad, ('AA', 'BB', 'CC', 'DD', 'EE'))),
           'asked': pad(name), 'name': '&asked', 'class': 0xCC00 | cls, 'specialization': spec,
           'low': struct.pack('<4I', 0, 1, 2, 1), 'high': struct.pack('<4I', 1, 9, 3, 9)}
    for g in GROUPS:
        out[g + '-highest'] = highest
        for n in range(9):
            got = lists.get('%s%d' % (g, n))
            out['%s-%d-list' % (g, n)], out['%s-%d-n' % (g, n)] = ('&' + got, 2) if got else (0, 0)
    return out


FULL = dict(wizard0='low', wizard8='high', cleric2='high', bard1='low', oghma4='low', oghma5='high')
SETS = {
    'wizard-first': ask('AA', 11, **FULL), 'wizard-second': ask('CC', 11, **FULL),
    'wizard-ninth': ask('DD', 11, **FULL), 'wizard-has-not': ask('EE', 11, **FULL),
    'cleric': ask('BB', 3, **FULL), 'cleric-has-not': ask('AA', 3, **FULL), 'bard': ask('AA', 2, **FULL),
    'deity': ask('AA', 3, 0x80000, **FULL), 'deity-later': ask('DD', 3, 0x80000, **FULL),
    'deity-has-not': ask('EE', 3, 0x80000, **FULL), 'deity-over-class': ask('BB', 11, 0x80000, **FULL),
    'lower-highest': ask('BB', 3, highest=3, cleric2='high'), 'no-lists': ask('AA', 11, highest=0),
    'not-a-spell': ask('ZZ', 11, **FULL),
    'past-highest': ask('AA', 11, highest=1, wizard5='low'),
}
