"""0x447CD0 CDamageReduction::IsGeneric, see damage_rows.py.

No types at all, or all six of the weapon types.
"""
import damage_rows as d

CASE = d.case(0x447CD0, 'CDamageReduction::IsGeneric')
build = d.build

SETS = {
    'none': {'entries': [(1, 1, ())], 'ask': [('IsGeneric', 0)]},
    'all': {'entries': [(1, 1, d.GENERIC), (1, 1, d.GENERIC[::-1]), (1, 1, d.GENERIC + (7, 9))], 'ask': [('IsGeneric', i) for i in range(3)]},
    'one-missing': {'entries': [(1, 1, d.GENERIC[:i] + d.GENERIC[i + 1:]) for i in range(6)], 'ask': [('IsGeneric', i) for i in range(6)]},
    'one-only': {'entries': [(1, 1, (t,)) for t in d.GENERIC + (3, 0x9000000)], 'ask': [('IsGeneric', i) for i in range(8)]},
}
