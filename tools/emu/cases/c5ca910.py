"""0x5CA910 CInfGame::GetSpellcasterDomainIndex: deity bit to column of LISTDOMN.

From the listing 0x5ca910..0x5ca9da: the lowest of the bits 0x8000..0x800000
that is set gives 0..8.  Without one it asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetSpellcasterDomainIndex', 0x5CA910, '?GetSpellcasterDomainIndex@CInfGame@@QAEIABI@Z',
    ret='u32', args=[('specialization', 'dword')], callees=['UtilAssert'])
build = accessor.builder(CASE)
SETS = {'bit%d' % i: {'specialization': 1 << i} for i in range(32)}
SETS.update({'none': {'specialization': 0}, 'all': {'specialization': -1},
             'two': {'specialization': 0x880000}, 'with-a-school': {'specialization': 0x204040}})
