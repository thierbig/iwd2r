"""0x4481A0 CDamageReductionList::GetBest, see damage_rows.py.

Entries above the enchantment, of the type, and not generic.
"""
import damage_rows as d

CASE = d.case(0x4481A0, 'CDamageReductionList::GetBest')
build = d.build

SETS = {
    'empty': {'entries': [], 'ask': [('GetBest', 0, 0)]},
    'types': {'entries': [(3, 1, (0,)), (9, 1, (0x100000,)), (12, 1, d.GENERIC), (20, 1, ()), (4, 1, (0, 0x100000))], 'ask': [('GetBest', 0, t) for t in (0, 0x100000, 0x4000000)]},
    'enchantment': {'entries': [(5, n, (0,)) for n in (1, 2, 3)] + [(9, 2, (0,))], 'ask': [('GetBest', n, 0) for n in (-1, 0, 1, 2, 3)]},
    'pools': {'entries': [(9, 1, (0,), 2), (5, 1, (0,)), (30, 1, (0,), 6), (6, 1, (0,), 50)], 'ask': [('GetBest', 0, 0)]},
}
