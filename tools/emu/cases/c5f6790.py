"""0x5F6790 CSpellResRefList::Get: the name at a place of the master list.

From the listing 0x5f6790..0x5f67e0: the address of entry `nIndex`; past the
count (unsigned) or without a list it asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CSpellResRefList::Get', 0x5F6790, '?Get@CSpellResRefList@@QAEABVCResRef@@AAI@Z', ret='addr',
    objects={'this': 'CSpellResRefList', 'names': None}, size={'this': 0x10, 'names': 24},
    fields={'list': ('this', 0, ('m_pList',), 4), 'count': ('this', 4, ('m_nCount',), 4),
            **{'name%d' % i: ('names', 8 * i, (), 8) for i in range(3)}},
    args=[('index', 'dword')], callees=['UtilAssert'])
build = accessor.builder(CASE)
SETS = {'at%d' % i: {'list': '&names', 'count': 3, 'index': i} for i in (0, 1, 2, 3, -1)}
SETS['no-list'] = {'list': 0, 'count': 3, 'index': 1}
