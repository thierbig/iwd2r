"""0x448130 CDamageReductionList::GetBestGeneric, see damage_rows.py.

The generic entry that takes most off, the first of equals; the argument is not read.
"""
import damage_rows as d

CASE = d.case(0x448130, 'CDamageReductionList::GetBestGeneric')
build = d.build

SETS = {
    'empty': {'entries': [], 'ask': [('GetBestGeneric', 5)]},
    'none-generic': {'entries': [(9, 1, (0,)), (3, 1, (0x100000,))], 'ask': [('GetBestGeneric', 0)]},
    'best': {'entries': [(3, 1, ()), (9, 1, (0,)), (7, 1, d.GENERIC), (7, 9, ()), (2, 1, ())], 'ask': [('GetBestGeneric', 5), ('GetBestGeneric', 0)]},
    'pools': {'entries': [(9, 1, (), 2), (5, 1, ()), (30, 1, (), 6), (6, 1, (), 50)], 'ask': [('GetBestGeneric', 5)]},
    'negative': {'entries': [(-4, 1, ()), (-2, 1, ())], 'ask': [('GetBestGeneric', 5)]},
}
