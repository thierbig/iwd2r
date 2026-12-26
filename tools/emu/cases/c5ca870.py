"""0x5CA870 CInfGame::GetSpellcasterClassMask: column of LISTSPLL to class bit.

From the listing 0x5ca870..0x5ca8e5 and its jump table at 0x5ca8e8: 0..6 are
0x2, 0x4, 0x8, 0x40, 0x80, 0x200, 0x400.  Anything else asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetSpellcasterClassMask', 0x5CA870, '?GetSpellcasterClassMask@CInfGame@@QAEIABI@Z', ret='u32',
    args=[('index', 'dword')], callees=['UtilAssert'])
build = accessor.builder(CASE)
SETS = {'index%d' % i: {'index': i} for i in (*range(9), 256, -1)}
